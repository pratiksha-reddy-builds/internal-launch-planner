"""Assignment Editor (Comms Planner): the core message, per-audience lines,
which pieces to write and the timeline. Pauses at Gate 2."""

from langgraph.types import interrupt

from newsroom.agents.audience import _last_note
from newsroom.agents.common import ask_model, prompt
from newsroom.deps import Deps
from newsroom.schemas import Approval, CommsPlan, Gate, RunStatus
from newsroom.state import LaunchState

EDITABLE = {"headline", "core_message", "supporting_points", "audience_lines", "pieces", "success_metrics"}


def planner_agent(state: LaunchState, deps: Deps) -> dict:
    audiences = [a.department for a in state["audience_plan"].audiences]
    plan, notes = ask_model(
        deps, "planner", ["main"], "planner",
        prompt(
            "Assignment Editor",
            "Write the comms plan: a headline, one core message, three supporting points, a 'what's in it for you' "
            "line per audience, the pieces to write for this tier and a timeline that follows the style guide.",
            fact_sheet=state["fact_sheet"],
            capability=state["capability"],
            audience_plan=state["audience_plan"],
            policy=state["policy_research"],
            docs=state["docs_research"],
            use_cases=state.get("use_cases", []),
            past_launches=state.get("memory_notes", []),
            editor_note=_last_note(state, Gate.PLAN),
        ),
        CommsPlan,
        {"launch_key": state["launch_key"]},
    )
    # Keep audience lines only for departments still in the audience after the policy check.
    lines = {dept: line for dept, line in plan.audience_lines.items() if dept in audiences}
    return {
        "plan": plan.model_copy(update={"audience_lines": lines}),
        "errors": notes,
        "status": RunStatus.WAITING_GATE_2,
    }


def gate_2_plan(state: LaunchState, deps: Deps) -> dict:
    decision: dict = interrupt({
        "type": "gate",
        "gate": Gate.PLAN.value,
        "plan": state["plan"].model_dump(mode="json"),
        "audience_plan": state["audience_plan"].model_dump(mode="json"),
        "policy": state["policy_research"].model_dump(mode="json"),
    })
    choice = decision.get("decision", "approve")
    edits = {k: v for k, v in decision.get("edits", {}).items() if k in EDITABLE}
    updates: dict = {
        "status": RunStatus.RUNNING,
        "approvals": [Approval(gate=Gate.PLAN, decision=choice, note=decision.get("note", ""), edits=edits)],
    }
    if choice == "edit" and edits:
        updates["plan"] = CommsPlan.model_validate({**state["plan"].model_dump(), **edits})
    return updates
