"""Shared building blocks for every connector.

- ToolError: the one error type agents handle. `retryable` tells the
  Managing Editor whether trying again could help.
- FailureSwitches: per-tool "break it" switches for the failure demo. A
  broken tool raises ToolError before doing any work.
- tool(): decorator that checks the switch and turns unexpected exceptions
  into ToolError, so a connector bug never crashes a run.
"""

from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

from pydantic import BaseModel

P = ParamSpec("P")
R = TypeVar("R")


class WriteResult(BaseModel):
    """What a write tool did. `created` is False when the idempotency key
    matched an earlier write and nothing new was made."""

    tool: str
    action: str
    location: str
    idempotency_key: str
    created: bool


class ToolError(Exception):
    def __init__(self, tool: str, reason: str, *, retryable: bool = False) -> None:
        super().__init__(f"{tool}: {reason}")
        self.tool = tool
        self.reason = reason
        self.retryable = retryable


class FailureSwitches:
    """In-memory on/off switches, one per tool name."""

    def __init__(self) -> None:
        self._broken: set[str] = set()

    def set(self, tool: str, *, broken: bool) -> None:
        if broken:
            self._broken.add(tool)
        else:
            self._broken.discard(tool)

    def is_broken(self, tool: str) -> bool:
        return tool in self._broken

    def broken_tools(self) -> list[str]:
        return sorted(self._broken)

    def reset(self) -> None:
        self._broken.clear()


switches = FailureSwitches()


def tool(name: str) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Mark a function as a connector tool called `name`."""

    def decorator(fn: Callable[P, R]) -> Callable[P, R]:
        @wraps(fn)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            if switches.is_broken(name):
                raise ToolError(name, "unavailable (switched off for the demo)", retryable=True)
            try:
                return fn(*args, **kwargs)
            except ToolError:
                raise
            except Exception as exc:  # noqa: BLE001 - any connector failure becomes a ToolError
                raise ToolError(name, f"{type(exc).__name__}: {exc}") from exc

        wrapper.tool_name = name  # type: ignore[attr-defined]
        return wrapper

    return decorator
