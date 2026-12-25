"""Helpers every agent uses: tool calls with retries, model calls with
fallback, and prompt formatting. Failures come back as ErrorNotes for the
Managing Editor's log rather than crashing the run."""

import json
from typing import TypeVar

from pydantic import BaseModel

from connectors.base import ToolError
from newsroom.deps import Deps
from newsroom.llm import generate_structured
from newsroom.schemas import ErrorNote

T = TypeVar("T", bound=BaseModel)


class ToolCallFailed(Exception):
    def __init__(self, error: ToolError, notes: list[ErrorNote]) -> None:
        super().__init__(str(error))
        self.error = error
        self.notes = notes


def call_tool(deps: Deps, step: str, fn, *args, attempts: int = 3, **kwargs):
    """Call a tool, retrying retryable failures with back-off. Returns (result, notes)."""
    notes: list[ErrorNote] = []
    for attempt in range(1, attempts + 1):
        try:
            return fn(*args, **kwargs), notes
        except ToolError as error:
            final = not error.retryable or attempt == attempts
            notes.append(ErrorNote(
                step=step, tool=error.tool, reason=error.reason, retryable=error.retryable,
                handled_by="stopped" if final else "retry",
            ))
            if final:
                raise ToolCallFailed(error, notes) from error
            deps.sleep(0.5 * 2 ** (attempt - 1))
    raise AssertionError("unreachable")


def handled(notes: list[ErrorNote], how: str) -> list[ErrorNote]:
    """Relabel the final note of a failed call with how the agent handled it."""
    if notes:
        notes = [*notes[:-1], notes[-1].model_copy(update={"handled_by": how})]
    return notes


def ask_model(deps: Deps, step: str, roles: list[str], agent: str, prompt: str, schema: type[T], context: dict):
    """Ask models in order (re-ask once each). Returns (result, notes)."""
    result, raw_notes = generate_structured([deps.models[r] for r in roles], agent, prompt, schema, context)
    notes = [
        ErrorNote(step=step, reason=note, handled_by="retry" if "attempt 1" in note else "fallback")
        for note in raw_notes
    ]
    return result, notes


def as_json(value) -> str:
    if isinstance(value, BaseModel):
        return value.model_dump_json(indent=2)
    if isinstance(value, list):
        return json.dumps([v.model_dump(mode="json") if isinstance(v, BaseModel) else v for v in value], indent=2)
    return json.dumps(value, indent=2, default=str)


def prompt(role: str, task: str, **inputs) -> str:
    """Build a prompt: who the agent is, what to do, and the inputs as JSON."""
    parts = [f"You are the {role} in Newsroom, a launch desk for a company's data team.", task]
    for name, value in inputs.items():
        parts.append(f"## {name}\n{as_json(value)}")
    return "\n\n".join(parts)
