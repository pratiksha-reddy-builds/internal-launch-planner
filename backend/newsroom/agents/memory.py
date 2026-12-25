"""Archivist (Adoption + Memory): recalls past launches at the start of a run
and saves this launch, with the editor-in-chief's corrections, at the end."""

from newsroom.deps import Deps
from newsroom.memory import LaunchRecord
from newsroom.schemas import Gate, RunStatus
from newsroom.state import LaunchState


def recall_agent(state: LaunchState, deps: Deps) -> dict:
    return {"memory_notes": deps.memory.notes()}


def archive_agent(state: LaunchState, deps: Deps) -> dict:
    gate_1 = [a for a in state["approvals"] if a.gate == Gate.AUDIENCE and a.decision == "edit"]
    fact_sheet, plan = state["fact_sheet"], state["plan"]
    deps.memory.save(LaunchRecord(
        launch_name=fact_sheet.launch_name,
        issue_number=state["issue_number"],
        announced_on=str(fact_sheet.go_live_date or ""),
        tier=int(state["audience_plan"].tier),
        audiences=[a.department for a in state["audience_plan"].audiences],
        headline=plan.headline,
        added_by_editor=[d for a in gate_1 for d in a.edits.get("added", [])],
        removed_by_editor=[d for a in gate_1 for d in a.edits.get("removed", [])],
        published=[entry.action_id for entry in state.get("actions_log", []) if entry.result],
    ))
    return {"status": RunStatus.DONE}
