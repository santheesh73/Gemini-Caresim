import asyncio
import secrets
from dataclasses import dataclass, field
from time import monotonic, time

from .engines import PERSONA, Behaviour, Memory, support_text
from .providers import Usage
from .schemas import Consent, Message, Safety, SessionView, Signal, Status


class Problem(Exception):
    def __init__(self, status: int, code: str, detail: str):
        self.status, self.code, self.detail = status, code, detail


@dataclass
class Event:
    text: str
    signals: set[Signal]
    consent: Consent


@dataclass
class Session:
    id: str = field(default_factory=lambda: secrets.token_urlsafe(18))
    token: str = field(default_factory=lambda: secrets.token_urlsafe(32))
    status: Status = "active"
    safety: Safety = "clear"
    consent: Consent = "refused"
    started: float = field(default_factory=time)
    touched: float = field(default_factory=monotonic)
    ended: float | None = None
    messages: list[Message] = field(
        default_factory=lambda: [
            Message(role="resident", text=PERSONA["opening"]),
        ]
    )
    events: list[Event] = field(default_factory=list)
    consent_events: list[tuple[int, Consent]] = field(default_factory=lambda: [(0, "refused")])
    memory: Memory = field(default_factory=Memory)
    behaviour: Behaviour = field(default_factory=Behaviour)
    usage: Usage = field(default_factory=Usage)
    turn_ids: dict[str, tuple[str, bool]] = field(default_factory=dict)
    pending: asyncio.Task | None = None
    version: int = 0

    def invalidate(self) -> None:
        self.version += 1
        if self.pending is not None and self.pending is not asyncio.current_task():
            self.pending.cancel()
            # Keep the task marker until it actually exits.
        self.touched = monotonic()

    def intervene(self, safety: Safety) -> None:
        self.invalidate()
        self.safety = safety
        self.status = "paused" if safety == "uncertain" else "safety_terminated"
        if self.status == "safety_terminated":
            self.ended = time()

    def view(self, mode) -> SessionView:
        return SessionView(
            id=self.id,
            status=self.status,
            safety=self.safety,
            support=support_text(self.safety),
            started_at=self.started,
            messages=self.messages,
            mode=mode,
        )


class Repository:
    def __init__(self, ttl: int):
        self.ttl = ttl
        self.sessions: dict[str, Session] = {}

    def expire(self) -> None:
        cutoff = monotonic() - self.ttl
        for identifier in [key for key, session in self.sessions.items() if session.touched < cutoff]:
            self.delete(self.sessions[identifier])

    def create(self) -> Session:
        self.expire()
        if len(self.sessions) >= 300:
            raise Problem(503, "capacity", "The simulator is busy. Try again in a few minutes.")
        session = Session()
        self.sessions[session.id] = session
        return session

    def get(self, identifier: str, authorization: str | None) -> Session:
        self.expire()
        session = self.sessions.get(identifier)
        if (
            session is None
            or not authorization
            or not authorization.isascii()
            or not secrets.compare_digest(authorization, f"Bearer {session.token}")
        ):
            raise Problem(404, "session_missing", "This session is unavailable or has expired.")
        return session

    def delete(self, session: Session) -> None:
        session.invalidate()
        self.sessions.pop(session.id, None)
