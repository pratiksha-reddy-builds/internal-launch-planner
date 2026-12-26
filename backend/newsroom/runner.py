"""Start, pause and resume launch runs. Used by the CLI, the tests and the API.

Run state is checkpointed after every step: in memory by default, or in a
SQLite file (sqlite_checkpointer) so a run paused at a gate survives a
restart.
"""

import inspect
import sqlite3
import uuid
from collections.abc import Callable, Iterator
from enum import Enum
from pathlib import Path

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
from pydantic import BaseModel

from connectors import base as connector_base
from newsroom import schemas
from newsroom.deps import Deps
from newsroom.graph import build_graph
from newsroom.llm import ModelOutputError
from newsroom.schemas import ErrorNote, RunStatus


def _checkpoint_types() -> list[tuple[str, str]]:
    """Our own types stored in checkpoints, allow-listed for the deserializer."""
    types = []
    for module in (schemas, connector_base):
        for name, obj in vars(module).items():
            if inspect.isclass(obj) and issubclass(obj, (BaseModel, Enum)) and obj.__module__ == module.__name__:
                types.append((module.__name__, name))
    return types


def _serde() -> JsonPlusSerializer:
    return JsonPlusSerializer(allowed_msgpack_modules=_checkpoint_types())


def make_checkpointer() -> InMemorySaver:
    return InMemorySaver(serde=_serde())


def sqlite_checkpointer(path: Path) -> SqliteSaver:
    path.parent.mkdir(parents=True, exist_ok=True)
    return SqliteSaver(sqlite3.connect(path, check_same_thread=False), serde=_serde())


class RunView(BaseModel):
    run_id: str
    done: bool
    waiting_for: dict | None = None  # the interrupt payload: a gate, open questions or a pasted ticket
    state: dict


class LaunchRunner:
    def __init__(self, deps: Deps, checkpointer: BaseCheckpointSaver | None = None) -> None:
        self.deps = deps
        self.graph = build_graph(deps, checkpointer=checkpointer or make_checkpointer())

    @staticmethod
    def _config(run_id: str) -> dict:
        return {"configurable": {"thread_id": run_id}, "recursion_limit": 60}

    def exists(self, run_id: str) -> bool:
        return bool(self.graph.get_state(self._config(run_id)).values)

    def view(self, run_id: str) -> RunView:
        snapshot = self.graph.get_state(self._config(run_id))
        pending = [i.value for task in snapshot.tasks for i in task.interrupts]
        return RunView(
            run_id=run_id,
            done=bool(snapshot.values) and not snapshot.next,
            waiting_for=pending[0] if pending else None,
            state=dict(snapshot.values),
        )

    def _stream(self, graph_input, run_id: str, on_step: Callable[[str, dict], None] | None) -> RunView:
        try:
            for node, update in self.stream_steps(graph_input, run_id):
                if on_step:
                    on_step(node, update)
        except ModelOutputError as exc:
            self._mark_failed(run_id, str(exc))
        return self.view(run_id)

    def _mark_failed(self, run_id: str, reason: str) -> None:
        """Every model for a step failed: end the run as failed, with the reason, instead of crashing.

        The update is applied as if from the last node, so the run has nothing left to do and
        can't be resumed; a failed run is started again rather than continued.
        """
        self.graph.update_state(
            self._config(run_id),
            {"status": RunStatus.FAILED,
             "errors": [ErrorNote(step="run", reason=f"AI model unavailable: {reason[:500]}", handled_by="stopped")]},
            as_node="archive",
        )

    def stream_steps(self, graph_input, run_id: str) -> Iterator[tuple[str, dict]]:
        """Yield (node name, state update) as each step finishes, until the run pauses or ends."""
        for chunk in self.graph.stream(graph_input, self._config(run_id), stream_mode="updates"):
            for node, update in chunk.items():
                if node != "__interrupt__":
                    yield node, update or {}

    def start(self, issue_number: int, run_id: str | None = None,
              on_step: Callable[[str, dict], None] | None = None) -> RunView:
        run_id = run_id or f"run-{uuid.uuid4().hex[:8]}"
        return self._stream({"run_id": run_id, "issue_number": issue_number}, run_id, on_step)

    def resume(self, run_id: str, answer, on_step: Callable[[str, dict], None] | None = None) -> RunView:
        return self._stream(Command(resume=answer), run_id, on_step)
