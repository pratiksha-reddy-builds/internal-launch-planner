"""Desk Editor (Audience + Tier): decides who the story is for and how big it
runs, then pauses at Gate 1 for the editor-in-chief."""

from langgraph.types import interrupt

from newsroom.agents.common import ToolCallFailed, ask_model, call_tool, handled, prompt
from newsroom.deps import Deps
from newsroom.schemas import Approval, Audience, AudiencePlan, Gate, RunStatus, Tier
from newsroom.state import LaunchState


def _last_note(state: LaunchState, gate: Gate) -> str:
    notes = [a.note for a in state.get("approvals", []) if a.gate == gate and a.decision == "reject"]
    return notes[-1] if notes else ""


def _from_directory(department, reason: str) -> Audience:
    return Audience(
        department=department.name, reason=reason, tech_level=department.tech_level,
        mailing_list=department.mailing_list, teams_channel=department.teams_channel,
    )


def audience_agent(state: LaunchState, deps: Deps) -> dict:
    errors = []
    try:
        departments, notes = call_tool(deps, "audience", deps.directory.list_departments)
        errors += notes
    except ToolCallFailed as failed:
        departments = []
        errors += handled(failed.notes, "fallback")

    plan, notes = ask_model(
        deps, "audience", ["nebius", "main"], "audience",
        prompt(
            "Desk Editor",
            "Choose the departments that need to hear about this launch and a tier: 1 = whole company, "
            "2 = specific departments, 3 = technical teams only. Give a reason for each department.",
            capability=state["capability"],
            who_uses_this=state["fact_sheet"].who_uses_this,
            departments=departments,
            past_launches=state.get("memory_notes", []),
            editor_note=_last_note(state, Gate.AUDIENCE),
        ),
        AudiencePlan,
        {"launch_key": state["launch_key"]},
    )
    errors += notes

    # The directory, not the model, is the source of truth for contact details.
    if departments:
        by_name = {d.name: d for d in departments}
        plan = plan.model_copy(update={"audiences": [
            _from_directory(by_name[a.department], a.reason) for a in plan.audiences if a.department in by_name
        ]})
    return {"audience_plan": plan, "errors": errors, "status": RunStatus.WAITING_GATE_1}


def gate_1_audience(state: LaunchState, deps: Deps) -> dict:
    plan = state["audience_plan"]
    decision: dict = interrupt({
        "type": "gate",
        "gate": Gate.AUDIENCE.value,
        "capability": state["capability"].model_dump(mode="json"),
        "audience_plan": plan.model_dump(mode="json"),
    })
    choice = decision.get("decision", "approve")
    updates: dict = {"status": RunStatus.RUNNING}
    edits = {}
    if choice == "edit":
        current = {a.department: a for a in plan.audiences}
        wanted = decision.get("audiences", list(current))
        directory = {d.name: d for d in deps.directory.list_departments()}
        audiences = [
            current[name] if name in current else _from_directory(directory[name], "Added by the editor-in-chief")
            for name in wanted if name in current or name in directory
        ]
        edits = {
            "added": [name for name in wanted if name not in current],
            "removed": [name for name in current if name not in wanted],
        }
        plan = plan.model_copy(update={"audiences": audiences, "tier": Tier(decision.get("tier", plan.tier))})
        updates["audience_plan"] = plan
    updates["approvals"] = [Approval(gate=Gate.AUDIENCE, decision=choice, note=decision.get("note", ""), edits=edits)]
    return updates
