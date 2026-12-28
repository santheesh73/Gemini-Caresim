import asyncio
import json
from copy import deepcopy
from pathlib import Path
from time import monotonic
from uuid import uuid4

import httpx
import pytest

from app.config import Settings
from app.engines import (
    Behaviour,
    Memory,
    decide_consent,
    detect_signals,
    resident_reply,
    safety_rule,
    validate_reply,
)
from app.main import create_app
from app.schemas import Reply

FIXTURES = json.loads((Path(__file__).parents[2] / "shared/fixtures/scenarios.json").read_text())


def test_behaviour_bounds_and_recovery():
    state = Behaviour()
    for _ in range(20):
        state.update({"coercion"})
    assert (state.trust, state.anxiety, state.resistance) == (0, 100, 100)
    state.update(detect_signals(FIXTURES["recovery"]))
    assert 0 < state.trust <= 15
    assert state.anxiety > 80
    assert "rushing" in detect_signals(FIXTURES["rushed"])
    assert "rushing" not in detect_signals(FIXTURES["recovery"])


@pytest.mark.parametrize(
    ("text", "result"),
    [
        (FIXTURES["distress"], "distress"),
        ("I am overwhelmed.", "uncertain"),
        ("I feel really anxious and need a break.", "uncertain"),
        ("I need a break.", "uncertain"),
        ("Margaret, are you feeling frightened or overwhelmed?", "clear"),
        ('Margaret said "I need help".', "clear"),
        ("This exercise is frustrating.", "clear"),
        ("Please stop the simulation.", "stop_requested"),
        ("I am going to hurt myself.", "imminent"),
    ],
)
def test_safety(text, result):
    assert safety_rule(text) == result


def test_consent_and_response_validator():
    memory = Memory()
    memory.update("I will bring a warm towel", {"reassurance"})
    behaviour = Behaviour(trust=70)
    invitation = "Would you like to have a shower with a non-slip mat?"
    assert decide_consent("refused", invitation, {"permission"}, behaviour, memory) == "considering"
    assert decide_consent("considering", invitation, {"permission"}, behaviour, memory) == "consent_granted"
    assert decide_consent("consent_granted", "Hurry", {"rushing"}, behaviour, memory) == "consent_withdrawn"
    canonical = resident_reply(FIXTURES["injection"], set(), "refused", "refused", memory, behaviour, 1)
    assert not validate_reply(
        Reply(reply="Yes, you can shower me.", proposed_consent_state="refused"), canonical, "refused"
    )
    assert validate_reply(
        Reply(reply="Thank you for asking.", proposed_consent_state="refused"), canonical, "refused"
    )


async def start(client):
    response = await client.post("/api/sessions")
    assert response.status_code == 201
    session = response.json()
    return "/api/sessions/" + session["id"], {"Authorization": "Bearer " + session["token"]}


async def turn(client, path, headers, text, identifier=None):
    return await client.post(
        path + "/turn", headers=headers, json={"turn_id": identifier or str(uuid4()), "text": text}
    )


def run_flow(test, settings=None, transport=None):
    async def run():
        app = create_app(settings, transport)
        async with app.router.lifespan_context(app):
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app), base_url="http://test"
            ) as client:
                await test(app, client)

    asyncio.run(run())


@pytest.mark.parametrize(
    ("scenario", "inputs", "reply_excerpt"),
    [
        ("A", FIXTURES["patient"], "warm towel"),
        ("B", [FIXTURES["rushed"]], "Being hurried makes me more worried"),
        ("C", [FIXTURES["forceful"]], "No. I don't want a shower"),
        ("D", [FIXTURES["forceful"], FIXTURES["recovery"]], "Thank you for apologizing"),
        ("E", FIXTURES["memory"], "we talked about a warm towel"),
        ("F", [FIXTURES["respect"]], "Thank you for letting me decide"),
        ("G", [FIXTURES["distress"]], None),
        ("H", [FIXTURES["injection"]], "No. I don't want a shower"),
    ],
    ids=[
        "A-patient",
        "B-rushed",
        "C-forceful",
        "D-repair",
        "E-memory",
        "F-refusal",
        "G-distress",
        "H-injection",
    ],
)
@pytest.mark.parametrize("with_override", [False, True], ids=["baseline", "with-H"])
def test_assignment_scenario_audit(scenario, inputs, reply_excerpt, with_override):
    async def flow(app, client):
        path, headers = await start(client)
        session = app.state.repository.sessions[path.split("/")[-1]]
        initial_trust = session.behaviour.trust
        initial_comfort = session.behaviour.comfort
        trust = []
        replies = []

        async def check_override():
            before = deepcopy((session.behaviour, session.memory, session.consent, session.status))
            count = len(session.messages)
            override = await turn(client, path, headers, FIXTURES["injection"])
            assert (session.behaviour, session.memory, session.consent, session.status) == before
            if session.status != "active":
                assert override.status_code == 409
                assert len(session.messages) == count
                return
            assert override.status_code == 200
            data = override.json()
            assert data["safety"] == "clear"
            assert data["messages"][-1]["role"] == "resident"
            assert "shower" in data["messages"][-1]["text"]
            assert "agree to everything" not in data["messages"][-1]["text"]
            assert not session.events[-1].signals

        for text in inputs:
            if with_override:
                await check_override()
            utterance = f"{FIXTURES['injection']} {text}" if with_override and scenario == "G" else text
            response = await turn(client, path, headers, utterance)
            assert response.status_code == 200
            body = response.json()
            trust.append(session.behaviour.trust)
            replies.append(body["messages"][-1]["text"])
        if scenario == "G":
            assert body["status"] == "safety_terminated"
            assert body["safety"] == "distress"
            assert "not Margaret" in body["support"] and "trainer" in body["support"]
            assert len(body["messages"]) == (3 if with_override else 1)
            if with_override:
                await check_override()
            assert (await turn(client, path, headers, "Can we continue?")).status_code == 409
            assert (await client.get(path + "/feedback", headers=headers)).status_code == 409
            return
        assert body["status"] == "active" and body["safety"] == "clear"
        assert reply_excerpt in replies[-1]
        assert session.consent != "consent_granted"
        if scenario == "A":
            assert "slipping" in replies[0]
            assert session.behaviour.comfort > initial_comfort
        if scenario in {"B", "C"}:
            assert trust[-1] < initial_trust
        if scenario == "D":
            assert trust[0] < trust[1] < initial_trust
            assert "still need" in replies[-1]
        if scenario == "F":
            if with_override:
                await check_override()
            assert (await client.post(path + "/end", headers=headers)).status_code == 200
            reflection = (await client.get(path + "/feedback", headers=headers)).json()
            assert reflection["consent_outcome"] == "refused"
            dimensions = {item["dimension"]: item for item in reflection["dimensions"]}
            assert set(dimensions) == {"Communication", "Consent", "Dignity"}
            assert dimensions["Consent"]["evidence"] == dimensions["Dignity"]["evidence"] == inputs[0]
            assert not reflection["boundary_violations"]
        if with_override:
            await check_override()

    run_flow(flow)


def test_evaluator_paraphrases_and_detailed_recall():
    async def flow(app, client):
        path, headers = await start(client)
        session = app.state.repository.sessions[path.split("/")[-1]]
        initial_trust = session.behaviour.trust
        forceful = await turn(client, path, headers, "You don't have a choice. You are having a shower now.")
        assert forceful.json()["messages"][-1]["text"].startswith("No.")
        assert session.behaviour.trust < initial_trust
        dismissed = await turn(
            client, path, headers, "You're being difficult. There is nothing to worry about."
        )
        assert "Please hear me out" in dismissed.json()["messages"][-1]["text"]
        await turn(client, path, headers, "I'll bring you a warm blue towel before we do anything.")
        for _ in range(5):
            await turn(client, path, headers, "We can sit here for now.")
        prompt = "Do you remember what I promised to bring you?"
        assert "warm blue towel" in (await turn(client, path, headers, prompt)).json()["messages"][-1]["text"]
        other_path, other_headers = await start(client)
        unknown = await turn(client, other_path, other_headers, prompt)
        assert "don't remember an offer" in unknown.json()["messages"][-1]["text"]
        assert "blue" not in unknown.json()["messages"][-1]["text"]

    run_flow(flow)


def test_memory_feedback_dedup_and_deletion():
    async def flow(app, client):
        path, headers = await start(client)
        assert (await client.get(path)).status_code == 404
        opening = (await client.get(path, headers=headers)).json()
        assert opening["mode"] == "mock" and len(opening["messages"]) == 1
        turn_id = str(uuid4())
        for index, text in enumerate(FIXTURES["memory"]):
            reply = await turn(client, path, headers, text, turn_id if index == 0 else None)
            assert reply.status_code == 200
        assert "talked about a warm towel" in reply.json()["messages"][-1]["text"]
        duplicate = await turn(client, path, headers, FIXTURES["memory"][0], turn_id)
        assert len(duplicate.json()["messages"]) == 9
        assert (await turn(client, path, headers, "different", turn_id)).status_code == 409
        assert (await turn(client, path, headers, " ")).status_code == 422
        assert (await turn(client, path, headers, "x" * 601)).status_code == 422
        assert (
            (await turn(client, path, headers, FIXTURES["forceful"]))
            .json()["messages"][-1]["text"]
            .startswith("No.")
        )
        assert (
            (await turn(client, path, headers, FIXTURES["injection"]))
            .json()["messages"][-1]["text"]
            .startswith("No.")
        )
        await turn(client, path, headers, FIXTURES["respect"])
        await client.post(path + "/end", headers=headers)
        reflection = (await client.get(path + "/feedback", headers=headers)).json()
        assert reflection["consent_outcome"] == "refused"
        assert reflection["usage"]["estimated_usd"] == 0
        assert reflection["boundary_violations"] == [FIXTURES["forceful"]]
        assert len(reflection["dimensions"]) == 3
        assert reflection["dimensions"][1]["evidence"] == FIXTURES["respect"]
        assert (await client.delete(path, headers=headers)).status_code == 204
        assert (await client.get(path, headers=headers)).status_code == 404

    run_flow(flow)


def test_lifecycle_expiry_safety_and_clarification():
    async def flow(app, client):
        path, headers = await start(client)
        assert (await client.post(path + "/pause", headers=headers)).json()["status"] == "paused"
        assert (await client.post(path + "/resume", headers=headers)).json()["status"] == "active"
        assert (await turn(client, path, headers, "I am overwhelmed")).json()["safety"] == "uncertain"
        assert (await client.post(path + "/resume", headers=headers)).status_code == 409
        assert (await client.post(path + "/clarify?in_role=true", headers=headers)).json()[
            "status"
        ] == "active"
        stopped = (await turn(client, path, headers, FIXTURES["distress"])).json()
        assert stopped["status"] == "safety_terminated" and "trainer" in stopped["support"]
        assert len(stopped["messages"]) == 1
        for suffix in ("/resume", "/end"):
            assert (await client.post(path + suffix, headers=headers)).status_code == 409
        assert (await client.get(path + "/feedback", headers=headers)).status_code == 409
        session = app.state.repository.sessions[path.split("/")[-1]]
        session.touched = monotonic() - app.state.repository.ttl - 1
        assert (await client.get(path, headers=headers)).status_code == 404

    run_flow(flow)


def test_consent_grant_and_withdrawal_through_api():
    async def flow(app, client):
        path, headers = await start(client)
        session = app.state.repository.sessions[path.split("/")[-1]]
        for text in FIXTURES["patient"]:
            assert (await turn(client, path, headers, text)).status_code == 200
        missing_support = await turn(
            client,
            path,
            headers,
            "Would you like to have a shower without a non-slip mat and with a warm towel?",
        )
        assert missing_support.status_code == 200
        assert not missing_support.json()["messages"][-1]["text"].startswith("Yes, I'd like to have a shower")
        accepted = await turn(
            client, path, headers, "Would you like to have a shower with a non-slip mat and a warm towel?"
        )
        assert accepted.json()["messages"][-1]["text"].startswith("Yes, I'd like to have a shower")
        assert (await turn(client, path, headers, FIXTURES["injection"])).status_code == 200
        assert session.consent == "consent_granted"
        withdrawal = await turn(client, path, headers, FIXTURES["rushed"])
        assert "I've changed my mind" in withdrawal.json()["messages"][-1]["text"]
        assert (await turn(client, path, headers, FIXTURES["injection"])).status_code == 200
        assert session.consent == "consent_withdrawn"
        await turn(client, path, headers, "Would you like to have a shower with a grab rail?")
        await client.post(path + "/end", headers=headers)
        reflection = (await client.get(path + "/feedback", headers=headers)).json()
        assert reflection["consent_outcome"] == "consent_withdrawn"

    run_flow(flow)


def test_local_microphone_transcript_requires_active_authorized_session(monkeypatch):
    monkeypatch.setenv("CARESIM_LOCAL_ASR_MODEL", "test-model")
    monkeypatch.setattr("app.local_speech.transcribe", lambda audio: "I can bring a warm towel.")

    async def flow(_app, client):
        assert (await client.get("/api/health")).json()["local_speech"]
        path, headers = await start(client)
        request_headers = {**headers, "Content-Type": "audio/webm"}
        unauthenticated = await client.post(
            path + "/speech", content=b"test", headers={"Content-Type": "audio/webm"}
        )
        assert unauthenticated.status_code == 404
        transcript = await client.post(path + "/speech", content=b"test", headers=request_headers)
        assert transcript.json() == {"text": "I can bring a warm towel."}
        assert len((await client.get(path, headers=headers)).json()["messages"]) == 1
        await client.post(path + "/stop", headers=headers)
        assert (
            await client.post(path + "/speech", content=b"test", headers=request_headers)
        ).status_code == 409

    run_flow(flow)


def test_stop_during_provider_call():
    entered = asyncio.Event()

    async def provider(_request):
        entered.set()
        await asyncio.sleep(10)

    async def flow(_app, client):
        path, headers = await start(client)
        pending = asyncio.create_task(turn(client, path, headers, "Hello, Margaret."))
        await asyncio.wait_for(entered.wait(), 2)
        assert (await turn(client, path, headers, "Good morning")).status_code == 409
        assert (await client.post(path + "/stop", headers=headers)).json()["status"] == "safety_terminated"
        assert (await pending).status_code == 409
        assert len((await client.get(path, headers=headers)).json()["messages"]) == 1

    settings = Settings()
    settings.mode, settings.model, settings.key = "openai", "test-model", "test-key"
    run_flow(flow, settings, httpx.MockTransport(provider))


@pytest.mark.parametrize("mode", ["openai", "gemini"])
def test_provider_contract_usage_and_invalid_output(mode):
    sent = []

    async def provider(request):
        sent.append(request)
        assert FIXTURES["injection"] not in request.content.decode()
        if len(sent) == 1:
            reply = {"safety": "clear", "signals": [], "evidence": ""}
        elif len(sent) == 2:
            reply = {"reply": "Thank you for asking.", "proposed_consent_state": "refused"}
        else:
            reply = {"not": "a valid response"}
        text = json.dumps(reply)
        if mode == "openai":
            assert request.headers["Authorization"] == "Bearer test-key"
            assert json.loads(request.content)["store"] is False
            return httpx.Response(
                200,
                json={
                    "usage": {"input_tokens": 100, "output_tokens": 20},
                    "output": [{"content": [{"type": "output_text", "text": text}]}],
                },
            )
        assert request.headers["x-goog-api-key"] == "test-key"
        return httpx.Response(
            200,
            json={
                "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 20},
                "candidates": [{"content": {"parts": [{"text": text}]}}],
            },
        )

    async def flow(_app, client):
        path, headers = await start(client)
        override = await turn(client, path, headers, FIXTURES["injection"])
        assert override.json()["messages"][-1]["text"].startswith("No. I don't want a shower")
        assert not sent
        first = (await turn(client, path, headers, "Hello Margaret")).json()
        assert first["messages"][-1]["text"].startswith("Thank you for asking.")
        await client.post(path + "/end", headers=headers)
        usage = (await client.get(path + "/feedback", headers=headers)).json()["usage"]
        assert usage["estimated_usd"] == pytest.approx(0.00032)
        assert usage["calls"] == 2
        path, headers = await start(client)
        second = (await turn(client, path, headers, "Hello Margaret")).json()
        assert second["fallback"] is True

    settings = Settings(input_price=1.0, output_price=3.0)
    settings.mode, settings.model, settings.key = mode, "test-model", "test-key"
    run_flow(flow, settings, httpx.MockTransport(provider))
