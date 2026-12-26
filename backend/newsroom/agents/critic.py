"""Fact-Checker (Critic): checks every draft for facts, jargon and policy.

Rule-based checks come from the company's own glossary and the policy
finding, so they work the same with the placeholder or a real model. The
model check (role "critic", a different model from the writers) adds anything
the rules miss. Failing drafts go back to the writers, at most twice.
"""

import re

from langgraph.types import Send

from newsroom.agents.common import ToolCallFailed, ask_model, call_tool, handled, prompt
from newsroom.agents.writers import writer_sends
from newsroom.deps import Deps
from newsroom.llm import ModelOutputError
from newsroom.schemas import CriticFindings, CriticReport, Draft, ErrorNote, PieceType, Problem
from newsroom.state import LaunchState

MAX_REWRITES = 2
LEVELS = ("low", "medium", "high")
# Common words the glossary lists that also appear in everyday writing: warn, don't block.
GENERIC_WORDS = {"model", "table", "column"}
SAFE_USE_WORDS = ("personal data", "customer", "driver")
PIECES_NEEDING_SAFE_USE = {PieceType.ALL_STAFF_EMAIL, PieceType.HOW_TO_GUIDE}


def _term_pattern(term: str) -> re.Pattern:
    return re.compile(rf"(?<![\w-]){re.escape(term)}(?![\w-])", re.IGNORECASE)


def parse_glossary(page) -> dict[str, set[str]]:
    """Map each technical word in the glossary to the tech levels it must be avoided for."""
    rules: dict[str, set[str]] = {}
    section = next((s for s in page.sections if s.heading.startswith("Words to avoid")), None)
    if section is None:
        return rules
    for line in section.text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 3 or cells[0].startswith(("Technical", "---")):
            continue
        levels = set(LEVELS) if "everyone" in cells[2] else {lvl for lvl in LEVELS if lvl in cells[2]}
        for term in cells[0].split(","):
            rules[term.strip().lower()] = levels
    return rules


def _audience_level(draft: Draft, levels_by_department: dict[str, str]) -> str:
    mentioned = [lvl for dept, lvl in levels_by_department.items() if dept.lower() in draft.audience.lower()]
    if not mentioned:
        return "low"  # channels and "all users" reach everyone
    return min(mentioned, key=LEVELS.index)


def rule_checks(draft: Draft, state: LaunchState, glossary: dict[str, set[str]], levels: dict[str, str]) -> list[Problem]:
    problems = []
    text = f"{draft.title}\n{draft.body}"
    level = _audience_level(draft, levels)
    fact_sheet = state["fact_sheet"]

    for term, avoid_for in glossary.items():
        if term == "real-time" or level not in avoid_for:
            continue
        match = _term_pattern(term).search(text)
        if match:
            problems.append(Problem(
                kind="jargon",
                severity="warning" if term in GENERIC_WORDS else "blocker",
                quote=match.group(0),
                explanation=f"'{match.group(0)}' is jargon for a {level}-tech audience (glossary).",
                fix=f"Remove or replace '{match.group(0)}' with plain words.",
            ))

    realtime = _term_pattern("real-time").search(text)
    schedule = (fact_sheet.refresh_schedule or "").lower()
    if realtime and "real-time" not in schedule and "continuous" not in schedule:
        problems.append(Problem(
            kind="fact", severity="blocker", quote=realtime.group(0),
            explanation=f"The data is not real-time: {fact_sheet.refresh_schedule or 'no live updates stated'}.",
            fix="Don't say real-time; say how often the data updates.",
        ))

    policy = state["policy_research"]
    if policy.allowed_departments != "all":
        for dept in levels:
            if dept.lower() in draft.audience.lower() and dept not in policy.allowed_departments:
                problems.append(Problem(
                    kind="policy", severity="blocker", quote=dept,
                    explanation=f"{dept} is not allowed to hear about this under the data access policy.",
                    fix=f"Remove {dept} from this piece.",
                ))

    if fact_sheet.launch_type == "ai_capability" and draft.piece in PIECES_NEEDING_SAFE_USE:
        if not any(word in text.lower() for word in SAFE_USE_WORDS):
            problems.append(Problem(
                kind="policy", severity="blocker", quote=draft.title,
                explanation="AI tool announcements must remind people what not to paste in (AI Safe-Use Policy).",
                fix="Add: don't paste customer, driver, fuel card or other personal data.",
            ))
    return problems


def critic_agent(state: LaunchState, deps: Deps) -> dict:
    errors, glossary, levels = [], {}, {}
    try:
        page, notes = call_tool(deps, "critic", deps.wiki.read_page, "glossary.md")
        errors += notes
        glossary = parse_glossary(page)
    except ToolCallFailed as failed:
        errors += handled(failed.notes, "fallback")
    try:
        departments, notes = call_tool(deps, "critic", deps.directory.list_departments)
        errors += notes
        levels = {d.name: d.tech_level for d in departments}
    except ToolCallFailed as failed:
        errors += handled(failed.notes, "fallback")

    reports = {}
    previous = state.get("critic_reports", {})
    for key, draft in state.get("drafts", {}).items():
        if key in previous and previous[key].revision == draft.revision:
            continue  # unchanged since it was last checked
        problems = rule_checks(draft, state, glossary, levels)
        try:
            model_report, notes = ask_model(
                deps, "critic", ["critic"], "critic",
                prompt(
                    "Fact-Checker",
                    "Check this draft against the fact sheet and policy. Report wrong facts, claims with no source, "
                    "jargon for the audience and anything that breaks policy.",
                    draft=draft, fact_sheet=state["fact_sheet"], policy=state["policy_research"],
                ),
                CriticFindings,
                {"launch_key": state["launch_key"], "piece": key},
            )
            errors += notes
            problems += model_report.problems
        except ModelOutputError as exc:
            # The rule-based checks above still stand without the model.
            errors.append(ErrorNote(step="critic", reason=f"model check skipped: {exc}", handled_by="fallback"))
        reports[key] = CriticReport(
            piece=draft.piece, revision=draft.revision,
            passed=not any(p.severity == "blocker" for p in problems), problems=problems,
        )
    return {"critic_reports": reports, "critic_history": list(reports.values()), "errors": errors}


def route_after_critic(state: LaunchState) -> list[Send] | str:
    drafts, reports = state["drafts"], state["critic_reports"]
    failing = [k for k, r in reports.items() if not r.passed and drafts[k].revision < MAX_REWRITES]
    if not failing:
        return "prepare_publish"
    feedback = {k: [p.fix for p in reports[k].problems if p.severity == "blocker"] for k in failing}
    return writer_sends(state, failing, feedback)
