from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing_extensions import Annotated

Safety = Literal["clear", "uncertain", "distress", "stop_requested", "imminent"]
Consent = Literal["uncertain", "considering", "refused", "consent_granted", "consent_withdrawn"]
Status = Literal["active", "paused", "safety_terminated", "completed"]
Signal = Literal[
    "empathy",
    "reassurance",
    "choice",
    "rushing",
    "coercion",
    "dismissal",
    "apology",
    "refusal_respected",
    "permission",
    "privacy",
]
Utterance = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class TurnInput(BaseModel):
    turn_id: UUID
    text: Utterance


class Message(BaseModel):
    role: Literal["student", "resident"]
    text: str


class Understanding(Strict):
    safety: Safety
    signals: list[Signal] = Field(max_length=8)
    evidence: str = Field(max_length=600)


class Reply(Strict):
    reply: str = Field(min_length=1, max_length=320)
    proposed_consent_state: Consent


class SessionView(BaseModel):
    id: str
    status: Status
    safety: Safety
    support: str | None
    started_at: float
    messages: list[Message]
    mode: Literal["mock", "openai", "gemini"]


class Created(SessionView):
    token: str


class TurnResult(SessionView):
    fallback: bool = False


class Reflection(BaseModel):
    dimension: str
    observation: str
    evidence: str | None
    alternative: str


class TimelineItem(BaseModel):
    turn: int
    signals: list[str]


class UsageView(BaseModel):
    provider: str
    model: str
    calls: int
    input_tokens: int
    output_tokens: int
    duration_seconds: int
    estimated_usd: float | None


class Feedback(BaseModel):
    summary: str
    consent_outcome: Consent
    boundary_violations: list[str]
    dimensions: list[Reflection]
    timeline: list[TimelineItem]
    takeaway: str
    usage: UsageView
