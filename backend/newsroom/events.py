"""Live trace events for the web app: one event per finished step, in
newsroom language ("Reporter gathered the facts"), plus pause and done
events. Kept in memory per run; the run itself is saved by the checkpointer.
"""

import threading
from datetime import datetime, timezone

ROLES = {
    "intake": "Reporter",
    "ask_data_team": "Reporter",
    "recall": "Archivist",
    "capability": "Beat Analyst",
    "audience": "Desk Editor",
    "gate_1": "Editor-in-Chief",
    "docs_research": "Docs Researcher",
    "policy_research": "Policy Researcher",
    "use_case_research": "Use-Case Researcher",
    "planner": "Assignment Editor",
    "gate_2": "Editor-in-Chief",
    "write_piece": "Writer",
    "fact_check": "Fact-Checker",
    "prepare_publish": "Publisher",
    "gate_3": "Editor-in-Chief",
    "publish": "Publisher",
    "archive": "Archivist",
}


def describe(node: str, update: dict) -> str:
    """One plain sentence about what a step did."""
    if node == "intake" and "fact_sheet" in update:
        sources = len(update["fact_sheet"].sources)
        asks = len(update.get("open_questions", []))
        return f"Gathered the facts on {update['fact_sheet'].launch_name} from {sources} sources" + (
            f"; {asks} question(s) for the data team" if asks else "")
    if node == "ask_data_team":
        return "Got answers from the data team"
    if node == "recall":
        notes = update.get("memory_notes", [])
        return f"Recalled {len(notes)} note(s) from past launches" if notes else "No past launches in memory yet"
    if node == "capability":
        return "Explained what people can do now, in plain English"
    if node == "audience" and "audience_plan" in update:
        plan = update["audience_plan"]
        return f"Proposed tier {int(plan.tier)} for {', '.join(a.department for a in plan.audiences)}"
    if node in ("gate_1", "gate_2", "gate_3") and update.get("approvals"):
        return f"Decision: {update['approvals'][-1].decision}"
    if node == "docs_research":
        return "Found related wiki pages, approved names and the house style"
    if node == "policy_research" and "policy_research" in update:
        finding = update["policy_research"]
        if finding.removed_departments:
            return f"Policy check removed {', '.join(finding.removed_departments)}"
        return "Policy check passed" if finding.policy_confirmed else "Policy not confirmed; audience narrowed"
    if node == "use_case_research":
        return f"Wrote {len(update.get('use_cases', []))} use cases"
    if node == "planner" and "plan" in update:
        return f"Planned: {update['plan'].headline}"
    if node == "write_piece" and update.get("drafts"):
        (piece, draft), = update["drafts"].items()
        return f"Drafted {piece.replace('_', ' ')} (revision {draft.revision})"
    if node == "fact_check" and "critic_reports" in update:
        reports = update["critic_reports"].values()
        failed = [r.piece.value.replace("_", " ") for r in reports if not r.passed]
        return f"Checked {len(reports)} drafts" + (f"; sent back: {', '.join(failed)}" if failed else "; all passed")
    if node == "prepare_publish":
        return f"Prepared {len(update.get('planned_actions', []))} actions for approval"
    if node == "publish":
        log = update.get("actions_log", [])
        return f"Published {sum(1 for e in log if e.result)} of {len(log)} actions"
    if node == "archive":
        return "Saved this launch to memory"
    return "Step finished"


class EventLog:
    """Append-only events per run, with a condition so streams can wait for new ones."""

    def __init__(self) -> None:
        self._events: dict[str, list[dict]] = {}
        self._cond = threading.Condition()

    def add(self, run_id: str, event: dict) -> None:
        event = {"at": datetime.now(timezone.utc).isoformat(), **event}
        with self._cond:
            self._events.setdefault(run_id, []).append(event)
            self._cond.notify_all()

    def step(self, run_id: str, node: str, update: dict) -> None:
        errors = [e.reason for e in update.get("errors", []) if e.handled_by != "retry"]
        self.add(run_id, {
            "type": "step", "node": node, "role": ROLES.get(node, node),
            "summary": describe(node, update), "notes": errors,
        })

    def count(self, run_id: str) -> int:
        with self._cond:
            return len(self._events.get(run_id, []))

    def since(self, run_id: str, index: int, timeout: float) -> list[dict]:
        """Events after `index`, waiting up to `timeout` seconds for at least one."""
        with self._cond:
            self._cond.wait_for(lambda: len(self._events.get(run_id, [])) > index, timeout=timeout)
            return self._events.get(run_id, [])[index:]
