"""Typed outputs for every agent. Agents return these, never free text, so the
next agent and the Fact-Checker can check them."""

from datetime import date, datetime, timezone
from enum import Enum, IntEnum
from typing import Literal

from pydantic import BaseModel, Field

from connectors.base import WriteResult


def _now() -> datetime:
    return datetime.now(timezone.utc)


# Reporter (intake)

class Source(BaseModel):
    kind: Literal["issue", "commit", "wiki", "directory"]
    ref: str
    title: str
    location: str


class DataClassification(BaseModel):
    item: str
    classification: Literal["public", "internal", "restricted"]


class FactSheet(BaseModel):
    launch_name: str
    launch_type: Literal["data_source", "integration", "platform_tool", "ai_capability"]
    summary: str
    owner: str
    go_live_date: date | None = None
    how_to_access: str | None = None
    refresh_schedule: str | None = None
    limitations: list[str] = []
    who_uses_this: list[str] = []
    data: list[DataClassification] = []
    sources: list[Source] = []


class OpenQuestion(BaseModel):
    """A fact the Reporter could not find. The run waits for the data team."""

    field: str
    question: str
    ask: str
    answer: str | None = None


# Beat Analyst (capability)

class Capability(BaseModel):
    plain_summary: str
    before: str
    after: str
    prerequisites: list[str] = []
    limits: list[str] = []
    technical_facts: list[str] = []


# Desk Editor (audience + tier)

class Tier(IntEnum):
    COMPANY = 1
    DEPARTMENTS = 2
    TECHNICAL = 3


class Audience(BaseModel):
    department: str
    reason: str
    tech_level: Literal["low", "medium", "high"]
    mailing_list: str
    teams_channel: str


class AudiencePlan(BaseModel):
    tier: Tier
    reason: str
    audiences: list[Audience]


# Researchers

class DocsFinding(BaseModel):
    related_pages: list[str] = []
    approved_names: list[str] = []
    guides_to_link: list[str] = []
    needs_new_guide: bool = False


class PolicyFinding(BaseModel):
    policy_confirmed: bool
    allowed_departments: list[str] | Literal["all"] = "all"
    restricted_items: list[str] = []
    required_caveats: list[str] = []
    access_route: str | None = None
    removed_departments: list[str] = []


class UseCase(BaseModel):
    department: str
    example: str


class UseCaseList(BaseModel):
    items: list[UseCase]


# Assignment Editor (comms plan)

class PieceType(str, Enum):
    ALL_STAFF_EMAIL = "all_staff_email"
    TEAMS_POST = "teams_post"
    INTRANET_STORY = "intranet_story"
    EXEC_SUMMARY = "exec_summary"
    HOW_TO_GUIDE = "how_to_guide"
    FAQ = "faq"
    HELPDESK_BRIEF = "helpdesk_brief"
    TRAINING_INVITE = "training_invite"


class Milestone(BaseModel):
    offset_days: int = Field(description="Days relative to launch day; negative is before")
    on: date
    what: str


class CommsPlan(BaseModel):
    headline: str
    core_message: str
    supporting_points: list[str]
    audience_lines: dict[str, str] = Field(description="Department -> 'what's in it for you' line")
    pieces: list[PieceType]
    timeline: list[Milestone]
    success_metrics: list[str] = []


# Writers and Fact-Checker

class Draft(BaseModel):
    piece: PieceType
    audience: str
    title: str
    body: str
    citations: list[str] = []
    revision: int = 0


class WriterOutput(BaseModel):
    """What a Writer's model fills in; the piece type and revision are added by the code."""

    audience: str
    title: str
    body: str
    citations: list[str] = []


class Problem(BaseModel):
    kind: Literal["fact", "jargon", "policy", "consistency", "style"]
    severity: Literal["blocker", "warning"]
    quote: str
    explanation: str
    fix: str


class CriticFindings(BaseModel):
    """What the Fact-Checker's model fills in; the verdict is worked out by the code."""

    problems: list[Problem] = []


class CriticReport(BaseModel):
    piece: PieceType
    revision: int
    passed: bool
    problems: list[Problem] = []


# Gates

class Gate(str, Enum):
    AUDIENCE = "gate_1_audience"
    PLAN = "gate_2_plan"
    PUBLISH = "gate_3_publish"


class Approval(BaseModel):
    gate: Gate
    decision: Literal["approve", "edit", "reject"]
    note: str = ""
    edits: dict = {}
    approved_action_ids: list[str] = []
    decided_at: datetime = Field(default_factory=_now)


# Publisher

class PlannedAction(BaseModel):
    """A write shown at Gate 3 before anything happens."""

    id: str
    tool: str
    description: str
    params: dict


class ActionLogEntry(BaseModel):
    action_id: str
    result: WriteResult | None = None
    error: str | None = None
    at: datetime = Field(default_factory=_now)


# Managing Editor

class ErrorNote(BaseModel):
    step: str
    tool: str | None = None
    reason: str
    retryable: bool = False
    handled_by: Literal["retry", "fallback", "asked_human", "stopped"]
    at: datetime = Field(default_factory=_now)


class RunStatus(str, Enum):
    RUNNING = "running"
    WAITING_FOR_ANSWER = "waiting_for_answer"
    WAITING_GATE_1 = "waiting_gate_1"
    WAITING_GATE_2 = "waiting_gate_2"
    WAITING_GATE_3 = "waiting_gate_3"
    DONE = "done"
    FAILED = "failed"
