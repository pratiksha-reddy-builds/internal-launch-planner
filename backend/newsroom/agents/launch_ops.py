"""Publisher (Launch Ops): the only agent that changes anything.

prepare_publish builds the list of writes (shown at Gate 3); after approval,
publish runs only the approved ones. Failed writes are logged, never retried
blindly."""

import re
from datetime import datetime, time

from langgraph.types import interrupt

from connectors.base import ToolError
from newsroom.agents.writers import writer_sends
from newsroom.deps import Deps
from newsroom.schemas import (
    ActionLogEntry,
    Approval,
    ErrorNote,
    Gate,
    PieceType,
    PlannedAction,
    RunStatus,
    Tier,
)
from newsroom.state import LaunchState

TRAINING_WORDS = ("walkthrough", "training")


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def plan_actions(state: LaunchState) -> list[PlannedAction]:
    drafts = state["drafts"]
    audience = state["audience_plan"]
    fact_sheet = state["fact_sheet"]
    lists = [a.mailing_list for a in audience.audiences]
    actions: list[PlannedAction] = []

    if email := drafts.get(PieceType.ALL_STAFF_EMAIL.value):
        actions.append(PlannedAction(
            id="email", tool="email",
            description=f"Create an email draft to {', '.join(lists)}: {email.title}",
            params={"to": lists, "subject": email.title, "body": email.body},
        ))
    if post := drafts.get(PieceType.TEAMS_POST.value):
        channels = ["#company-news"] if audience.tier == Tier.COMPANY else [a.teams_channel for a in audience.audiences]
        for channel in channels:
            actions.append(PlannedAction(
                id=f"teams-{_slug(channel)}", tool="teams",
                description=f"Post to {channel}", params={"channel": channel, "text": post.body},
            ))
    for piece, suffix in ((PieceType.HOW_TO_GUIDE, "how-to"), (PieceType.FAQ, "faq")):
        if page := drafts.get(piece.value):
            actions.append(PlannedAction(
                id=f"wiki-{suffix}", tool="wiki_publish",
                description=f"Publish wiki page: {page.title}",
                params={"slug": f"{state['launch_key']}-{suffix}", "title": page.title, "markdown": page.body},
            ))
    if invite := drafts.get(PieceType.TRAINING_INVITE.value):
        session = next((m for m in state["plan"].timeline if any(w in m.what.lower() for w in TRAINING_WORDS)), None)
        if session:
            start = datetime.combine(session.on, time(11, 0))
            actions.append(PlannedAction(
                id="calendar-training", tool="calendar",
                description=f"Book '{invite.title}' on {session.on:%a %d %b} at 11:00 for {', '.join(lists)}",
                params={"title": invite.title, "start": start.isoformat(), "duration_minutes": 30,
                        "attendees": lists, "description": invite.body},
            ))
    follow_up = next((m for m in state["plan"].timeline if m.offset_days > 7), None)
    actions.append(PlannedAction(
        id="github-follow-up", tool="github_write",
        description=f"Create follow-up ticket: adoption check for {fact_sheet.launch_name}",
        params={"op": "create_issue", "title": f"Follow-up: adoption check for {fact_sheet.launch_name}",
                "body": (f"Check how many people are using {fact_sheet.launch_name}"
                         + (f" on {follow_up.on:%d %B %Y}" if follow_up else "")
                         + f" and draft a follow-up if needed.\n\nPart of #{state['issue_number']}"),
                "labels": ["ridgeline"]},
    ))
    actions.append(PlannedAction(
        id="github-label", tool="github_write",
        description=f"Mark ticket #{state['issue_number']} as announced",
        params={"op": "add_labels", "number": state["issue_number"], "labels": ["announced"]},
    ))
    return actions


def prepare_publish(state: LaunchState, deps: Deps) -> dict:
    return {"planned_actions": plan_actions(state), "status": RunStatus.WAITING_GATE_3}


def gate_3_publish(state: LaunchState, deps: Deps) -> dict:
    decision: dict = interrupt({
        "type": "gate",
        "gate": Gate.PUBLISH.value,
        "drafts": {k: d.model_dump(mode="json") for k, d in state["drafts"].items()},
        "critic_reports": {k: r.model_dump(mode="json") for k, r in state["critic_reports"].items()},
        "planned_actions": [a.model_dump(mode="json") for a in state["planned_actions"]],
    })
    choice = decision.get("decision", "approve")
    approved = decision.get("approved_action_ids", "all")
    if approved == "all":
        approved = [a.id for a in state["planned_actions"]]
    edits = decision.get("edits", {})
    updates: dict = {
        "status": RunStatus.RUNNING,
        "approvals": [Approval(
            gate=Gate.PUBLISH, decision=choice, note=decision.get("note", ""),
            edits=edits, approved_action_ids=approved if choice != "reject" else [],
        )],
    }
    if edits:
        updates["drafts"] = {
            piece: state["drafts"][piece].model_copy(update={"body": body})
            for piece, body in edits.items() if piece in state["drafts"]
        }
    return updates


def route_after_gate_3(state: LaunchState):
    last = state["approvals"][-1]
    if last.decision == "reject":
        pieces = list(state["drafts"])
        return writer_sends(state, pieces, {p: [last.note] for p in pieces if last.note})
    return "publish"


def _run(action: PlannedAction, key: str, deps: Deps):
    p = action.params
    if action.tool == "email":
        return deps.outbox.create_email_draft(p["to"], p["subject"], p["body"], key)
    if action.tool == "teams":
        return deps.outbox.post_to_teams(p["channel"], p["text"], key)
    if action.tool == "wiki_publish":
        return deps.outbox.publish_wiki_page(p["slug"], p["title"], p["markdown"], key)
    if action.tool == "calendar":
        return deps.outbox.book_calendar_event(
            p["title"], datetime.fromisoformat(p["start"]), p["duration_minutes"], p["attendees"], p["description"], key,
        )
    if action.tool == "github_write" and p["op"] == "create_issue":
        return deps.github.create_issue(p["title"], p["body"], p["labels"], key)
    if action.tool == "github_write" and p["op"] == "add_labels":
        return deps.github.add_labels(p["number"], p["labels"], key)
    raise ToolError(action.tool, f"unknown action {action.id}")


def publish(state: LaunchState, deps: Deps) -> dict:
    approval = state["approvals"][-1]
    log, errors = [], []
    for action in plan_actions(state):  # rebuilt so Gate 3 text edits are what gets published
        if action.id not in approval.approved_action_ids:
            continue
        try:
            result = _run(action, f"{state['run_id']}:{action.id}", deps)
            log.append(ActionLogEntry(action_id=action.id, result=result))
        except ToolError as error:
            log.append(ActionLogEntry(action_id=action.id, error=error.reason))
            errors.append(ErrorNote(step="publish", tool=error.tool, reason=error.reason,
                                    retryable=error.retryable, handled_by="stopped"))
    return {"actions_log": log, "errors": errors}
