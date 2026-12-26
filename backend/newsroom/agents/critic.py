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
QUOTE_GUARD = True  # drop model findings whose quote isn't in the draft (evals switch it off to compare)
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
    # A helpdesk brief prepares support staff; it isn't an announcement to their department.
    if policy.allowed_departments != "all" and draft.piece != PieceType.HELPDESK_BRIEF:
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
        problems, notes = check_draft(draft, state, glossary, levels, deps)
        errors += notes
        reports[key] = CriticReport(
            piece=draft.piece, revision=draft.revision,
            passed=not any(p.severity == "blocker" for p in problems), problems=problems,
        )
    return {"critic_reports": reports, "critic_history": list(reports.values()), "errors": errors}


CRITIC_TASK = """Check ONE draft announcement against the fact sheet and policy. Report only real problems:

1. fact (blocker): a claim that contradicts the fact sheet, or a specific claim (date, number, access step,
   feature, limit) the fact sheet does not support.
2. jargon (blocker): a technical word the audience would not understand, judged by the audience's tech level.
3. policy (blocker): promising data or access the policy does not allow, or telling people to do something
   the policy forbids. Missing required caveats only count in the all-staff email and the how-to guide; short
   posts, FAQs, summaries, invites and briefs don't need the full list.
4. style (warning only): unclear or clumsy wording.

Rules:
- "quote" must be copied exactly from the draft, a few words long, showing the problem.
- Do not report statements that are correct, help contacts, sign-offs, headings, or things the fact sheet or
  capability summary supports. Restating a limit or a safe-use rule is correct, not a problem. Paraphrases
  of supported facts are fine.
- Words the glossary approves for everyone (e.g. EIA, WTI, Brent) are not jargon.
- If the draft has no real problems, return an empty list. An empty list is a good answer."""


def critic_task() -> str:
    return CRITIC_TASK  # read at call time so evals can compare prompt versions


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def check_draft(draft: Draft, state, glossary: dict[str, set[str]], levels: dict[str, str], deps: Deps):
    """Rule-based checks plus the Fact-Checker model. Returns (problems, error notes).

    Model findings whose quote isn't in the draft are dropped: a quote that doesn't exist is a sign
    the model invented the problem.
    """
    problems = rule_checks(draft, state, glossary, levels)
    notes = []
    try:
        findings, notes = ask_model(
            deps, "critic", ["critic"], "critic",
            prompt(
                "Fact-Checker",
                critic_task(),
                draft=draft,
                audience_tech_level=_audience_level(draft, levels),
                fact_sheet=state["fact_sheet"],
                capability_summary=state["capability"] if state.get("capability") else None,
                policy=state["policy_research"],
            ),
            CriticFindings,
            {"launch_key": state["launch_key"], "piece": draft.piece.value},
        )
        text = _normalize(f"{draft.title} {draft.body}")
        problems += [
            p for p in findings.problems
            if not QUOTE_GUARD or (_normalize(p.quote) and _normalize(p.quote) in text)
        ]
    except ModelOutputError as exc:
        # The rule-based checks above still stand without the model.
        notes.append(ErrorNote(step="critic", reason=f"model check skipped: {exc}", handled_by="fallback"))
    return problems, notes


def route_after_critic(state: LaunchState) -> list[Send] | str:
    drafts, reports = state["drafts"], state["critic_reports"]
    failing = [k for k, r in reports.items() if not r.passed and drafts[k].revision < MAX_REWRITES]
    if not failing:
        return "prepare_publish"
    feedback = {k: [p.fix for p in reports[k].problems if p.severity == "blocker"] for k in failing}
    return writer_sends(state, failing, feedback)
