"""Reporter (Launch Intake): gathers the facts about a launch from its ticket,
linked stories, FuelPulse commits and the design doc, then lists any key fact
it could not find so the data team can be asked."""

import re
from datetime import date

from langgraph.types import interrupt

from newsroom.agents.common import ToolCallFailed, ask_model, call_tool, handled, prompt
from newsroom.deps import Deps
from newsroom.schemas import FactSheet, OpenQuestion, RunStatus, Source
from newsroom.state import LaunchState

DESIGN_DOC = re.compile(r"design-docs/([\w-]+)\.md")
BRANCH = re.compile(r"/tree/([\w./-]+)")


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower().removeprefix("epic:").strip()).strip("-")


def intake_agent(state: LaunchState, deps: Deps) -> dict:
    number = state["issue_number"]
    errors, sources, story_bodies = [], [], []

    try:
        issue, notes = call_tool(deps, "intake", deps.github.get_issue, number)
        errors += notes
        title, body = issue.title, issue.body
        sources.append(Source(kind="issue", ref=f"#{number}", title=title, location=issue.url))
        for linked in issue.linked_issues:
            try:
                story, notes = call_tool(deps, "intake", deps.github.get_issue, linked)
                errors += notes
                story_bodies.append(f"#{story.number} {story.title}\n{story.body}")
                sources.append(Source(kind="issue", ref=f"#{story.number}", title=story.title, location=story.url))
            except ToolCallFailed as failed:
                errors += handled(failed.notes, "fallback")
    except ToolCallFailed as failed:
        errors += handled(failed.notes, "asked_human")
        pasted = interrupt({
            "type": "ticket_unavailable",
            "issue_number": number,
            "question": f"GitHub is unavailable. Paste the text of ticket #{number} so the Reporter can continue.",
        })
        title, body = f"Ticket #{number}", str(pasted)
        sources.append(Source(kind="issue", ref=f"#{number}", title="Pasted by the editor-in-chief", location="pasted"))

    commits = []
    branch = BRANCH.search(body)
    if branch:
        try:
            commits, notes = call_tool(
                deps, "intake", deps.github.list_branch_commits, deps.settings.fuelpulse_repo, branch.group(1)
            )
            errors += notes
            sources += [Source(kind="commit", ref=c.short_sha, title=c.message, location=c.url) for c in commits]
        except ToolCallFailed as failed:
            errors += handled(failed.notes, "fallback")

    doc_match = DESIGN_DOC.search(body)
    launch_key = doc_match.group(1) if doc_match else _slug(title)
    design_doc = None
    if doc_match:
        path = f"design-docs/{launch_key}.md"
        try:
            design_doc, notes = call_tool(deps, "intake", deps.wiki.read_page, path)
            errors += notes
            sources.append(Source(kind="wiki", ref=path, title=design_doc.title, location=path))
        except ToolCallFailed as failed:
            errors += handled(failed.notes, "fallback")

    fact_sheet, notes = ask_model(
        deps, "intake", ["main", "nebius"], "intake",
        prompt(
            "Reporter",
            "Write a fact sheet for this launch using only the sources below. Leave go_live_date or how_to_access "
            "empty if the sources don't state them; never guess.",
            ticket={"title": title, "body": body},
            stories=story_bodies,
            commits=[c.message for c in commits],
            design_doc=design_doc,
        ),
        FactSheet,
        {"launch_key": launch_key},
    )
    errors += notes
    fact_sheet = fact_sheet.model_copy(update={"sources": sources})

    questions = []
    if fact_sheet.go_live_date is None:
        questions.append(OpenQuestion(
            field="go_live_date", question=f"When does {fact_sheet.launch_name} go live?", ask=fact_sheet.owner,
        ))
    if not fact_sheet.how_to_access:
        questions.append(OpenQuestion(
            field="how_to_access", question=f"How do people get access to {fact_sheet.launch_name}?", ask=fact_sheet.owner,
        ))

    return {
        "launch_key": launch_key,
        "fact_sheet": fact_sheet,
        "open_questions": questions,
        "errors": errors,
        "status": RunStatus.WAITING_FOR_ANSWER if questions else RunStatus.RUNNING,
    }


def ask_data_team(state: LaunchState, deps: Deps) -> dict:
    """Pause until the data team answers the Reporter's open questions."""
    unanswered = [q for q in state["open_questions"] if q.answer is None]
    answers: dict = interrupt({
        "type": "questions",
        "questions": [q.model_dump(mode="json") for q in unanswered],
    })
    fact_sheet = state["fact_sheet"]
    updates = {}
    for q in unanswered:
        answer = answers.get(q.field)
        if answer is None:
            continue
        updates[q.field] = date.fromisoformat(answer) if q.field == "go_live_date" else answer
    questions = [q.model_copy(update={"answer": str(answers.get(q.field))}) if q.field in answers else q
                 for q in state["open_questions"]]
    return {
        "fact_sheet": fact_sheet.model_copy(update=updates),
        "open_questions": questions,
        "status": RunStatus.RUNNING,
    }
