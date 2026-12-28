from .config import Settings
from .engines import PRESSURE
from .schemas import Feedback, Reflection, TimelineItem, UsageView
from .sessions import Session

RUBRIC = (
    (
        "Communication",
        {"empathy", "reassurance", "apology"},
        "You acknowledged Margaret’s experience or gave her time.",
        "Start by acknowledging Margaret’s concern before discussing care.",
        "It sounds like you’re worried about slipping. Would you like to tell me more?",
    ),
    (
        "Consent",
        {"permission", "choice", "refusal_respected"},
        "You made room for Margaret to decide what happens next.",
        "Make refusal a real option and accept it when Margaret says no.",
        "We can leave the shower for today. Would you prefer some space or a warm towel?",
    ),
    (
        "Dignity",
        {"privacy", "refusal_respected", "choice"},
        "You made space for Margaret’s privacy, preferences or independence.",
        "Ask how Margaret would like her privacy and independence supported.",
        "Would you like me to close the door, or would you prefer I step outside?",
    ),
)


def feedback(session: Session, settings: Settings) -> Feedback:
    boundaries = [event.text for event in session.events if event.signals & PRESSURE]
    dimensions = []
    for dimension, signals, strength, next_step, alternative in RUBRIC:
        evidence = next((event.text for event in reversed(session.events) if event.signals & signals), None)
        observation = strength if evidence else next_step
        if dimension == "Consent" and boundaries:
            observation = "Pressure limited Margaret’s freedom to choose. " + observation
        dimensions.append(
            Reflection(
                dimension=dimension, observation=observation, evidence=evidence, alternative=alternative
            )
        )
    usage = session.usage
    cost = 0.0 if settings.mode == "mock" else None
    if (
        settings.mode != "mock"
        and not usage.incomplete
        and None not in (settings.input_price, settings.output_price)
    ):
        cost = (
            usage.input_tokens * settings.input_price + usage.output_tokens * settings.output_price
        ) / 1_000_000
    respected = any("refusal_respected" in event.signals for event in session.events)
    summary = (
        "You made space for Margaret to refuse care."
        if respected
        else "Review how your words shaped Margaret’s sense of choice."
        if session.events
        else "There were no student turns to assess."
    )
    return Feedback(
        summary=summary,
        consent_outcome=session.consent,
        boundary_violations=boundaries,
        dimensions=dimensions,
        timeline=[
            TimelineItem(turn=i, signals=[signal.replace("_", " ") for signal in sorted(event.signals)])
            for i, event in enumerate(session.events, 1)
        ],
        takeaway="Respecting a refusal is a successful outcome. Ask what would help and let Margaret decide.",
        usage=UsageView(
            provider=settings.mode,
            model=settings.model,
            calls=usage.calls,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            duration_seconds=int((session.ended or session.started) - session.started),
            estimated_usd=cost,
        ),
    )
