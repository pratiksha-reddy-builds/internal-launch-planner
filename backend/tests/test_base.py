import pytest

from connectors.base import ToolError, switches, tool


@tool("demo_tool")
def working() -> str:
    return "ok"


@tool("demo_tool")
def buggy() -> str:
    raise KeyError("missing")


def test_tool_runs_when_switch_is_on():
    assert working() == "ok"


def test_switched_off_tool_fails_as_retryable():
    switches.set("demo_tool", broken=True)
    with pytest.raises(ToolError) as error:
        working()
    assert error.value.tool == "demo_tool"
    assert error.value.retryable


def test_switch_can_be_turned_back_on():
    switches.set("demo_tool", broken=True)
    switches.set("demo_tool", broken=False)
    assert working() == "ok"
    assert switches.broken_tools() == []


def test_unexpected_error_becomes_tool_error():
    with pytest.raises(ToolError) as error:
        buggy()
    assert "KeyError" in error.value.reason
    assert not error.value.retryable
