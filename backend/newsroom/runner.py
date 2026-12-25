"""Start, pause and resume launch runs. Used by the CLI, the tests and (in
step 5) the API. Run state is checkpointed in memory for now."""

import inspect
import uuid
from enum import Enum

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.types import Command
from pydantic import BaseModel

from connectors import base as connector_base
from newsroom import schemas
from newsroom.deps import Deps
from newsroom.graph import build_graph


def _checkpoint_types() -> list[tuple[str, str]]:
    """Our own types stored in checkpoints, allow-listed for the deserializer."""
    types = []
    for module in (schemas, connector_base):
        for name, obj in vars(module).items():
            if inspect.isclass(obj) and issubclass(obj, (BaseModel, Enum)) and obj.__module__ == module.__name__:
                types.append((module.__name__, name))
    return types


def make_checkpointer() -> InMemorySaver:
    return InMemorySaver(serde=JsonPlusSerializer(allowed_msgpack_modules=_checkpoint_types()))


class RunView(BaseModel):
    run_id: str
    done: bool
    waiting_for: dict | None = None  # the interrupt payload: a gate, open questions or a pasted ticket
    state: dict

    model_config = {"arbitrary_types_allowed": True}


class LaunchRunner:
    def __init__(self, deps: Deps) -> None:
        self.deps = deps
        self.graph = build_graph(deps, checkpointer=make_checkpointer())

    @staticmethod
    def _config(run_id: str) -> dict:
        return {"configurable": {"thread_id": run_id}, "recursion_limit": 60}

    def view(self, run_id: str) -> RunView:
        snapshot = self.graph.get_state(self._config(run_id))
        pending = [i.value for task in snapshot.tasks for i in task.interrupts]
        return RunView(
            run_id=run_id,
            done=not snapshot.next,
            waiting_for=pending[0] if pending else None,
            state=dict(snapshot.values),
        )

    def start(self, issue_number: int, run_id: str | None = None) -> RunView:
        run_id = run_id or f"run-{uuid.uuid4().hex[:8]}"
        self.graph.invoke({"run_id": run_id, "issue_number": issue_number}, self._config(run_id))
        return self.view(run_id)

    def resume(self, run_id: str, answer) -> RunView:
        self.graph.invoke(Command(resume=answer), self._config(run_id))
        return self.view(run_id)
