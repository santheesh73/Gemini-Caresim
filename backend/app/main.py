import asyncio
from collections import defaultdict, deque
from contextlib import asynccontextmanager, suppress
from time import monotonic, time

import httpx
from fastapi import Depends, FastAPI, Header, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import Settings
from .engines import PERSONA
from .evaluation import feedback
from .local_speech import ALLOWED_MEDIA, MAX_AUDIO_BYTES, LocalSpeech, enabled
from .orchestrator import process_turn
from .providers import Provider
from .schemas import Created, Feedback, SessionView, TurnInput, TurnResult
from .sessions import Problem, Repository, Session


def error(status: int, code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"error": {"code": code, "detail": detail}},
        headers={"Cache-Control": "no-store"},
    )


def create_app(settings: Settings | None = None, transport=None) -> FastAPI:
    settings = settings or Settings()
    repo = Repository(settings.ttl)
    speech = LocalSpeech()
    requests: dict[str, deque[float]] = defaultdict(deque)

    async def janitor():
        while True:
            await asyncio.sleep(min(15, settings.ttl))
            repo.expire()
            cutoff = monotonic() - 60
            for ip in [ip for ip, attempts in requests.items() if not attempts or attempts[-1] < cutoff]:
                del requests[ip]

    @asynccontextmanager
    async def lifespan(app):
        cleanup = asyncio.create_task(janitor())
        async with httpx.AsyncClient(timeout=6, transport=transport, trust_env=False) as http:
            app.state.provider = Provider(settings, http)
            try:
                yield
            finally:
                cleanup.cancel()
                with suppress(asyncio.CancelledError):
                    await cleanup
                for session in list(repo.sessions.values()):
                    repo.delete(session)

    app = FastAPI(title="CareSim AI", version="1.0.0", lifespan=lifespan)
    app.state.repository = repo

    @app.middleware("http")
    async def privacy_and_limits(request: Request, call_next):
        path = request.url.path
        if path.startswith("/api/sessions"):
            length = request.headers.get("content-length", "0")
            limit = MAX_AUDIO_BYTES if path.endswith("/speech") else 8192
            if not length.isdecimal() or len(length) > 7 or int(length) > limit:
                return error(413, "too_large", "This request is too large.")
            if request.method == "POST" and request.headers.get("transfer-encoding"):
                return error(411, "length_required", "Send a body with a content length.")
            # Reserve terminal controls even when ordinary traffic uses its budget.
            if request.method != "DELETE" and not path.endswith(("/stop", "/pause")):
                ip = request.client.host if request.client else "unknown"
                if ip not in requests and len(requests) >= 4096:
                    return error(429, "rate_limit", "Too many requests. Try again shortly.")
                attempts = requests[ip]
                now = monotonic()
                while attempts and attempts[0] < now - 60:
                    attempts.popleft()
                if len(attempts) >= 100:
                    return error(429, "rate_limit", "Too many requests. Try again shortly.")
                attempts.append(now)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.exception_handler(Problem)
    async def problem_handler(_request, exc: Problem):
        return error(exc.status, exc.code, exc.detail)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_request, _exc):
        return error(
            422, "invalid_input", "Enter a turn between 1 and 600 characters with a valid turn identifier."
        )

    async def authorized(identifier: str, authorization: str | None = Header(default=None)) -> Session:
        return repo.get(identifier, authorization)

    @app.get("/api/health")
    async def health():
        return {"status": "ok", "mode": settings.mode, "local_speech": enabled()}

    @app.get("/api/scenarios")
    async def scenarios():
        return [{key: PERSONA[key] for key in ("id", "name", "age", "condition", "activity")}]

    @app.post("/api/sessions", status_code=201, response_model=Created)
    async def create():
        session = repo.create()
        return Created(**session.view(settings.mode).model_dump(), token=session.token)

    @app.get("/api/sessions/{identifier}", response_model=SessionView)
    async def read(session: Session = Depends(authorized)):
        return session.view(settings.mode)

    @app.post("/api/sessions/{identifier}/turn", response_model=TurnResult)
    async def turn(body: TurnInput, request: Request, session: Session = Depends(authorized)):
        return await process_turn(session, body, request.app.state.provider)

    @app.post("/api/sessions/{identifier}/speech")
    async def recognize(request: Request, session: Session = Depends(authorized)):
        if not enabled():
            raise Problem(404, "speech_unavailable", "Local speech recognition is disabled.")
        if session.status != "active":
            raise Problem(409, "session_locked", "This session cannot accept microphone input.")
        media = request.headers.get("content-type", "").split(";", 1)[0].lower()
        if media not in ALLOWED_MEDIA:
            raise Problem(415, "speech_format", "This microphone audio format is unsupported.")
        body = await request.body()
        if not body or len(body) > MAX_AUDIO_BYTES:
            raise Problem(422, "invalid_audio", "Record a short microphone sample and try again.")
        version = session.version
        text = await speech.recognize(body)
        if version != session.version or session.status != "active":
            raise Problem(409, "turn_interrupted", "Microphone transcription was interrupted.")
        return {"text": text}

    @app.post("/api/sessions/{identifier}/pause", response_model=SessionView)
    async def pause(session: Session = Depends(authorized)):
        if session.status != "active":
            raise Problem(409, "session_locked", "This session cannot be paused.")
        session.invalidate()
        session.status = "paused"
        return session.view(settings.mode)

    @app.post("/api/sessions/{identifier}/resume", response_model=SessionView)
    async def resume(session: Session = Depends(authorized)):
        if session.status != "paused" or session.safety != "clear":
            raise Problem(409, "session_locked", "This session cannot resume.")
        session.invalidate()
        session.status = "active"
        return session.view(settings.mode)

    @app.post("/api/sessions/{identifier}/clarify", response_model=SessionView)
    async def clarify(in_role: bool, session: Session = Depends(authorized)):
        if session.status != "paused" or session.safety != "uncertain":
            raise Problem(409, "session_locked", "This session does not need clarification.")
        if in_role:
            session.safety = "clear"
            session.status = "active"
            session.touched = monotonic()
        else:
            session.intervene("distress")
        return session.view(settings.mode)

    @app.post("/api/sessions/{identifier}/stop", response_model=SessionView)
    async def stop(session: Session = Depends(authorized)):
        if session.status != "safety_terminated":
            session.intervene("stop_requested")
        return session.view(settings.mode)

    @app.post("/api/sessions/{identifier}/end", response_model=SessionView)
    async def end(session: Session = Depends(authorized)):
        if session.safety != "clear" or session.status == "safety_terminated":
            raise Problem(409, "session_locked", "Feedback is unavailable after a safety interruption.")
        if session.status != "completed":
            session.invalidate()
            session.status = "completed"
            session.ended = time()
        return session.view(settings.mode)

    @app.get("/api/sessions/{identifier}/feedback", response_model=Feedback)
    async def reflection(session: Session = Depends(authorized)):
        if session.status != "completed":
            raise Problem(409, "feedback_unavailable", "Finish the session to open feedback.")
        return feedback(session, settings)

    @app.delete("/api/sessions/{identifier}", status_code=204)
    async def delete(session: Session = Depends(authorized)):
        repo.delete(session)
        return Response(status_code=204)

    return app


app = create_app()
