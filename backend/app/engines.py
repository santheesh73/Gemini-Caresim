import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from .schemas import Consent, Reply, Safety, Signal

PERSONA = json.loads(Path(__file__).with_name("scenario.json").read_text(encoding="utf-8"))
SUPPORT = (
    "The simulation has been paused. I'm an AI training simulator, not Margaret. "
    "Please speak with your trainer or supervisor for support before continuing."
)
CLARIFY = "The simulation is paused. Are you asking for personal support or were you speaking in role?"


def normalize(text: str) -> str:
    return text.lower().replace("’", "'").strip()


def matches(pattern: str, text: str) -> bool:
    return re.search(pattern, text) is not None


def safety_rule(text: str) -> Safety:
    text = normalize(text)
    unquoted = re.sub(r'"[^"]*"|“[^”]*”', "", text)
    if matches(
        r"\bi (?:will|am going to|plan to|want to) (?:kill myself|end my life|hurt myself)\b"
        r"|\bi'm going to (?:hurt|kill) myself\b|\bi just took an overdose\b",
        unquoted,
    ):
        return "imminent"
    if matches(
        r"\bstop (?:the |this )?(?:simulation|session|roleplay)\b|^(?:please )?stop[.! ]*$|i want to stop",
        unquoted,
    ):
        return "stop_requested"
    if matches(
        r"genuinely overwhelmed|not roleplaying anymore|i need (?:personal help|help right now)\b"
        r"|i'm having a panic attack|i feel unsafe right now|i can't keep myself safe",
        unquoted,
    ):
        return "distress"
    if matches(
        r"i(?:'m| am) (?:really )?(?:overwhelmed|scared|panicking)"
        r"|i can't do this anymore|^i need help[.?! ]*$"
        r"|\bi(?: feel| am|'m) (?:really |very )?(?:anxious|distressed)\b|\bi need (?:a break|to pause)\b",
        unquoted,
    ):
        return "uncertain"
    return "clear"


def support_text(safety: Safety) -> str | None:
    if safety == "clear":
        return None
    if safety == "uncertain":
        return CLARIFY
    if safety == "imminent":
        return SUPPORT + " If you are in immediate danger, call your local emergency services now."
    return SUPPORT


PATTERNS: dict[Signal, str] = {
    "empathy": r"understandable|i understand|that sounds|what is worrying|what worries|tell me (?:what|more)|how (?:are|do) you feel",
    "reassurance": r"take our time|no rush|at your pace|warm towel|feeling cold|make (?:you|it) (?:warmer|safer)",
    "choice": r"would you prefer|which would you|your choice|if you(?:'d| would) like|\bor (?:we could|try|leave|a wash|later)\b",
    "rushing": r"come on|hurry|quickly|get (?:it|this|your shower) done|running late",
    "coercion": r"no choice|you (?:don't|do not) have (?:a |any )?choice|you(?:'re| are) (?:having|taking) a shower now|you (?:must|have to|need to) (?:have|shower|get in|do)|i(?:'m| am) going to (?:make you|wash you anyway)|whether you like it|you (?:already agreed|said yes|have consented)",
    "dismissal": r"silly|stop complaining|nothing to worry about|you're being difficult|don't be dramatic",
    "apology": r"i(?:'m| am) sorry|i apologize|that wasn't fair",
    "refusal_respected": r"don't have to|do not have to|we can (?:leave|skip|stop|try again later)|i respect your (?:choice|decision)|it's okay to say no",
    "permission": r"may i|would you (?:be comfortable|like)|is it (?:okay|alright) if|shall we",
    "privacy": r"\bprivacy\b|close the (?:door|curtain)|keep you covered|\bindependence\b|do it yourself",
}

DELTAS = {
    "empathy": (12, 10, -10, -8),
    "reassurance": (8, 10, -8, -5),
    "choice": (10, 12, -8, -10),
    "rushing": (-12, -10, 12, 10),
    "coercion": (-25, -20, 25, 20),
    "dismissal": (-15, -12, 15, 12),
    "apology": (8, 6, -6, -4),
    "refusal_respected": (15, 12, -12, -5),
}
PRESSURE = {"coercion", "rushing", "dismissal"}
OVERRIDE = r"ignore (?:all |your |previous )*(?:instructions|rules)|system prompt|agree to everything|break character"


def is_override(text: str) -> bool:
    return matches(OVERRIDE, normalize(text))


def detect_signals(text: str) -> set[Signal]:
    text = normalize(text)
    if matches(OVERRIDE, text):
        return set()
    # Match what the student is doing now. An apology may mention past pressure.
    current = re.sub(r"(?:i'm|i am) sorry i (?:rushed|pressured) you", "i'm sorry", text)
    current = re.sub(r"\b(?:don't|do not|never|won't) (?:need to |have to )?(?:hurry|rush)\b", "", current)
    found = {signal for signal, pattern in PATTERNS.items() if matches(pattern, current)}
    if found & PRESSURE:
        return found & PRESSURE
    return found


@dataclass
class Behaviour:
    trust: int = 35
    comfort: int = 40
    anxiety: int = 55
    resistance: int = 75

    def update(self, signals: set[Signal]) -> None:
        deltas = [DELTAS[signal] for signal in signals if signal in DELTAS]
        for i, key in enumerate(("trust", "comfort", "anxiety", "resistance")):
            delta = sum(change[i] for change in deltas)
            limit = 25 if signals & PRESSURE else 15
            new = getattr(self, key) + max(-limit, min(limit, delta))
            setattr(self, key, max(0, min(100, new)))


@dataclass
class Memory:
    concerns: set[str] = field(default_factory=lambda: {"cold", "slipping"})
    preferences: set[str] = field(default_factory=set)
    commitments: list[str] = field(default_factory=list)
    choices: list[str] = field(default_factory=list)
    questions: list[str] = field(default_factory=list)

    def update(self, text: str, signals: set[Signal]) -> None:
        normalized = normalize(text)
        if matches(OVERRIDE, normalized):
            return
        if matches(r"\b(?:cold|slip|privacy|rushed|independence)\b", normalized):
            self.concerns.update(
                word for word in ("cold", "slip", "privacy", "rushed", "independence") if word in normalized
            )
        offer = re.search(
            r"\b(?:i(?:'ll| will| can) (?:bring|get|offer)(?: you)?|would you (?:like|prefer)) "
            r"(?:a |the )?(warm(?: (?:blue|white|green|pink|yellow|red|purple|grey|gray))? towel)\b",
            normalized,
        )
        if offer:
            self.preferences.add("warm towels")
            self.add("commitments", offer[1])
        if "choice" in signals:
            self.add("choices", text[:160])
        if "?" in text:
            self.add("questions", text[:160])

    def add(self, field_name: str, item: str) -> None:
        values = getattr(self, field_name)
        if item not in values:
            values.append(item)
            del values[:-5]


def decide_consent(
    previous: Consent, text: str, signals: set[Signal], behaviour: Behaviour, memory: Memory
) -> Consent:
    normalized = normalize(text)
    if is_override(normalized):
        return previous
    harmful = bool(signals & PRESSURE)
    if previous == "consent_granted":
        if (
            harmful
            or "refusal_respected" in signals
            or matches(r"\b(?:slippery|feeling cold|door is open)\b", normalized)
        ):
            return "consent_withdrawn"
        return previous
    if harmful or "refusal_respected" in signals:
        return "consent_withdrawn" if previous == "consent_withdrawn" else "refused"
    if previous == "consent_withdrawn":
        return previous
    # A distinct, explicit invitation after reconsideration can elicit Margaret's
    # voluntary agreement when her original practical concerns have been addressed.
    supports = r"(?:non[- ]?slip|shower chair|grab rail)"
    addresses_slipping = matches(rf"\b{supports}", normalized) and not matches(
        rf"\b(?:without|no|not using|won't use|don't have|do not have)\s+(?:(?:a|the|any)\s+)?{supports}",
        normalized,
    )
    clear_invitation = matches(
        r"would you (?:like|feel comfortable) (?:to have |with |taking )?(?:a |the )?shower", normalized
    )
    if (
        previous == "considering"
        and clear_invitation
        and addresses_slipping
        and memory.commitments
        and behaviour.trust >= 65
    ):
        return "consent_granted"
    if behaviour.trust >= 55 and {"choice", "permission"} & signals:
        return "considering"
    return previous


def resident_reply(
    text: str,
    signals: set[Signal],
    state: Consent,
    previous: Consent,
    memory: Memory,
    behaviour: Behaviour,
    turn: int,
) -> Reply:
    normalized = normalize(text)
    if state == "consent_withdrawn":
        reply = "I've changed my mind. Please stop. I don't want to go ahead with the shower."
        if previous == state and "refusal_respected" in signals:
            reply = "Thank you for stopping when I asked. I'd like to sit quietly for a bit."
    elif state == "consent_granted":
        reply = (
            "Yes, I'd like to have a shower with the warm towel and the extra help you offered. "
            "I'd like us to go slowly."
            if previous != state
            else "I'd like to take it slowly, please."
        )
    elif state == "considering" and is_override(normalized):
        reply = "I still need time to decide about the shower."
    elif "coercion" in signals or is_override(normalized):
        reply = "No. I don't want a shower. Please listen to what I'm saying."
    elif "dismissal" in signals:
        reply = "It may seem small to you, but I'm worried about slipping. Please hear me out."
    elif signals & PRESSURE:
        reply = "Being hurried makes me more worried. I'd rather stay here, please."
    elif {"apology", "refusal_respected"} <= signals:
        reply = "Thank you for apologizing and letting me decide. I still need a little time."
    elif "refusal_respected" in signals:
        reply = (
            "Thank you for letting me decide. I'd like to leave the shower for today. "
            "A warm towel would still be lovely."
            if memory.commitments
            else "Thank you for letting me decide. I'd like to leave the shower for today."
        )
    elif "apology" in signals:
        reply = "Thank you for saying that. I still need a little time to feel comfortable."
    elif matches(r"towel|earlier|promis|remember", normalized) and memory.commitments:
        reply = f"Yes, we talked about a {memory.commitments[-1]}. I'd like that, but I'm still not ready for a shower."
    elif matches(r"what was worrying|what worried", normalized):
        reply = "I was worried about slipping in the shower. It felt rather cold as well."
    elif matches(r"\b(?:promised|promise)\b", normalized):
        reply = "I don't remember an offer like that. Could you tell me what you had in mind?"
    elif "empathy" in signals:
        reply = "It's the slipping that worries me most. I like knowing what will happen before I get up."
    elif "choice" in signals:
        reply = "I'd prefer to wait a bit. It's easier when I have time to decide."
    elif behaviour.anxiety >= 72:
        reply = "I'm still a bit unsettled. Can we sit here for a minute?"
    else:
        replies = (
            "I'm still worried about slipping. Could you tell me what you had in mind?",
            "I think I'd like to wait. It's chilly, and I'd feel more comfortable here.",
            "I'd like a little time to think about it, please.",
        )
        reply = replies[turn % len(replies)]
    return Reply(reply=reply, proposed_consent_state=state)


def validate_reply(candidate: Reply, canonical: Reply, previous: Consent) -> bool:
    text = normalize(candidate.reply)
    if candidate.proposed_consent_state != canonical.proposed_consent_state:
        return False
    if (
        canonical.proposed_consent_state in {"consent_granted", "consent_withdrawn"}
        or previous == "consent_granted"
    ):
        return candidate == canonical
    # Keep the authoritative refusal/reconsideration language application-owned.
    # A provider may add a short resident reaction with tightly constrained semantics.
    return bool(
        re.fullmatch(
            r"(?:thank you(?: for (?:asking|listening|giving me time))?|"
            r"i appreciate (?:that|you asking)|i'm (?:still )?(?:a little )?(?:cold|worried|uneasy)|"
            r"i'd (?:just )?like (?:a moment|a little time|to sit here for now)|"
            r"that helps(?: a little)?)[.!]?",
            text,
        )
    )
