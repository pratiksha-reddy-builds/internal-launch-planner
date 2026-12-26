"""LaunchState: the shared state for one launch run, checkpointed after every step.

Fields that parallel agents write to (researchers, writers, Fact-Checker) use
reducers, so results from branches running at the same time are merged
instead of overwriting each other.
"""

import operator
from typing import Annotated, TypedDict

from newsroom.schemas import (
    ActionLogEntry,
    Approval,
    AudiencePlan,
    Capability,
    CommsPlan,
    CriticReport,
    DocsFinding,
    Draft,
    ErrorNote,
    FactSheet,
    OpenQuestion,
    PlannedAction,
    PolicyFinding,
    RunStatus,
    UseCase,
)


def merge_dicts(current: dict | None, update: dict | None) -> dict:
    """Combine dict updates key by key; later values win for the same key."""
    return {**(current or {}), **(update or {})}


class LaunchState(TypedDict, total=False):
    # Run
    run_id: str
    issue_number: int
    launch_key: str
    status: RunStatus

    # Reporter and Beat Analyst
    fact_sheet: FactSheet
    open_questions: list[OpenQuestion]
    capability: Capability

    # Archivist (read at the start of a run)
    memory_notes: list[str]

    # Desk Editor
    audience_plan: AudiencePlan

    # Researchers (run in parallel)
    docs_research: DocsFinding
    house_style: str  # style guide + glossary text, for the Assignment Editor and Writers
    policy_research: PolicyFinding
    use_cases: Annotated[list[UseCase], operator.add]

    # Assignment Editor
    plan: CommsPlan

    # Writers and Fact-Checker (run in parallel, one entry per piece)
    drafts: Annotated[dict[str, Draft], merge_dicts]
    critic_reports: Annotated[dict[str, CriticReport], merge_dicts]
    critic_history: Annotated[list[CriticReport], operator.add]

    # Gates and Publisher
    approvals: Annotated[list[Approval], operator.add]
    planned_actions: list[PlannedAction]
    actions_log: Annotated[list[ActionLogEntry], operator.add]

    # Managing Editor
    errors: Annotated[list[ErrorNote], operator.add]
    retries: Annotated[dict[str, int], merge_dicts]
