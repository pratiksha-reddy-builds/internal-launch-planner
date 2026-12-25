"""The three Researchers, run in parallel after Gate 1:
- Docs Researcher: related wiki pages, approved names, guides to link
- Policy Researcher: who may see the data and what caveats are required;
  narrows the audience when the policy says so
- Use-Case Researcher: concrete "what you can do now" examples per department
"""

from newsroom.agents.common import ToolCallFailed, ask_model, call_tool, handled, prompt
from newsroom.deps import Deps
from newsroom.schemas import Audience, DocsFinding, PolicyFinding, Tier, UseCaseList
from newsroom.state import LaunchState

POLICY_PAGES = ["policies/data-access-policy.md", "policies/ai-safe-use-policy.md"]
FALLBACK_TEAM = "Data & Analytics"


def docs_research_agent(state: LaunchState, deps: Deps) -> dict:
    errors, hits = [], []
    try:
        hits, notes = call_tool(deps, "docs_research", deps.wiki.search, state["fact_sheet"].launch_name, limit=8)
        errors += notes
    except ToolCallFailed as failed:
        errors += handled(failed.notes, "fallback")
    finding, notes = ask_model(
        deps, "docs_research", ["main"], "docs_research",
        prompt(
            "Docs Researcher",
            "From these wiki search results, list related pages, the approved names to use, guides worth linking, "
            "and whether a new how-to guide is needed.",
            fact_sheet=state["fact_sheet"],
            search_results=hits,
        ),
        DocsFinding,
        {"launch_key": state["launch_key"]},
    )
    return {"docs_research": finding, "errors": errors + notes}


def policy_research_agent(state: LaunchState, deps: Deps) -> dict:
    errors, pages = [], []
    try:
        for path in POLICY_PAGES:
            page, notes = call_tool(deps, "policy_research", deps.wiki.read_page, path)
            errors += notes
            pages.append(page)
    except ToolCallFailed as failed:
        errors += handled(failed.notes, "fallback")
        finding = PolicyFinding(
            policy_confirmed=False,
            allowed_departments=[FALLBACK_TEAM],
            required_caveats=["Policy not confirmed: announce to the Data & Analytics team only until it is checked."],
        )
    else:
        finding, notes = ask_model(
            deps, "policy_research", ["main"], "policy_research",
            prompt(
                "Policy Researcher",
                "Check this launch against the policies. List the departments allowed to hear about it ('all' if "
                "everyone), restricted items, caveats the announcement must include, and the access route.",
                fact_sheet=state["fact_sheet"],
                audience_plan=state["audience_plan"],
                policies=pages,
            ),
            PolicyFinding,
            {"launch_key": state["launch_key"]},
        )
        errors += notes

    updates: dict = {"errors": errors}
    plan = state["audience_plan"]
    if finding.allowed_departments != "all":
        allowed = set(finding.allowed_departments)
        kept = [a for a in plan.audiences if a.department in allowed]
        removed = [a.department for a in plan.audiences if a.department not in allowed]
        if not kept and FALLBACK_TEAM in allowed:
            team = deps.directory.get_department(FALLBACK_TEAM)
            kept = [Audience(
                department=team.name, reason="Policy not confirmed", tech_level=team.tech_level,
                mailing_list=team.mailing_list, teams_channel=team.teams_channel,
            )]
            plan = plan.model_copy(update={"tier": Tier.TECHNICAL})
        if removed:
            finding = finding.model_copy(update={"removed_departments": removed})
            updates["audience_plan"] = plan.model_copy(update={"audiences": kept})
    updates["policy_research"] = finding
    return updates


def use_case_research_agent(state: LaunchState, deps: Deps) -> dict:
    use_cases, notes = ask_model(
        deps, "use_case_research", ["main"], "use_cases",
        prompt(
            "Use-Case Researcher",
            "Write one concrete 'here is what you can do now' example for each department, tied to work they "
            "already do.",
            capability=state["capability"],
            audience_plan=state["audience_plan"],
        ),
        UseCaseList,
        {"launch_key": state["launch_key"]},
    )
    return {"use_cases": use_cases.items, "errors": notes}
