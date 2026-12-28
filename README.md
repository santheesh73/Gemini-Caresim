# CareSim AI

**Practise with empathy. Care with dignity.**

Care students need a way to practise responding when a resident declines care. CareSim AI is a voice-first training prototype in which a learner speaks with Margaret, a fictional 82-year-old who is reluctant to shower. The objective is to respond to the person and respect the decision, including a refusal.

![CareSim AI landing page](docs/screenshots/landing.png)

![Live simulation with a remembered towel offer](docs/screenshots/simulation.png)

## What the prototype does

- Provides a briefing, audio checks, a live conversation, a trainer-referral screen, and end-of-session reflection.
- Supports browser speech recognition with a reviewable draft, adjustable speech synthesis, captions, replay, mute and text entry.
- Keeps bounded memory of concerns, offers and behavioural events. Pressure can produce a stronger refusal. An apology can start rebuilding trust.
- Keeps consent and safety under application control. Margaret can refuse, reconsider, explicitly consent and withdraw. Accepting her refusal is a positive outcome.
- Cancels active roleplay on a safety stop or learner distress. Normal completion presents feedback and excerpts on communication, consent and dignity.
- Offers offline model-free demo mode and optional OpenAI or Gemini through server-side structured-output adapters.

## Run locally

Requires Python 3.11+ and Node.js 24. The project was checked on Windows with Python 3.14 and Node.js 24. Use two terminals from this directory.

**PowerShell API**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

**macOS or Linux API**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.lock
cd backend
../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

**Web**

```sh
cd frontend
npm ci
npm run dev
```

Open [CareSim AI](http://localhost:3000), [API health](http://localhost:8000/api/health) or [API explorer](http://localhost:8000/docs). Default mode is a deterministic demo. No key is required. Try the [synthetic scenario fixtures](shared/fixtures/scenarios.json) through the UI. Browser speech recognition can still require a browser-vendor service.

### Optional local speech recognition

The local microphone recorder stops after 14 seconds and transcribes the captured audio. Review the draft before sending it.

If your browser's speech service stalls, install the optional packages in `backend/requirements-speech.txt` in the backend environment and set `CARESIM_LOCAL_ASR_MODEL` to the absolute path of an existing English CTranslate2 Whisper model directory. Restart the API. CareSim then sends the short microphone sample to that API and uses the model on its CPU. The API decodes at most 15 seconds and does not save the sample. Leave this option unset to use the browser's native service. Only enable it on a server you control and trust with microphone input.

The Windows demo used [Faster Whisper Tiny English](https://huggingface.co/Systran/faster-whisper-tiny.en). After installing the optional packages, run `python -c "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-tiny.en', local_dir='tmp/whisper-tiny.en')"` from the repository root. The weights are only needed on the machine running local recognition.

## Model configuration

Copy `.env.example` to `.env` at the repository root. Restart FastAPI after changing its configuration.

| Setting | Purpose |
| --- | --- |
| `CARESIM_PROVIDER` | `mock`, `openai`, or `gemini` |
| `CARESIM_MODEL` | A currently supported structured-output model enabled for your provider account |
| `OPENAI_API_KEY`, `GEMINI_API_KEY` | Server-side key for the selected adapter |
| `CARESIM_TTL_SECONDS` | Inactivity expiration, default 1800 |
| `CARESIM_ORIGINS` | Exact browser origins separated by commas |
| `CARESIM_INPUT_USD_PER_MILLION`, `CARESIM_OUTPUT_USD_PER_MILLION` | Optional published rates for the configured model |
| `NEXT_PUBLIC_API_URL` | Web API base. Set in `frontend/.env.local` for a non-default local endpoint, or in Vercel when building |

For OpenAI, `gpt-6.1-terra` is an example model for the Responses adapter. For Gemini, select a current `generateContent` model that supports JSON Structured Outputs. Model IDs stay in configuration so they can be updated independently. [OpenAI model reference](https://developers.openai.com/api/docs/models/gpt-6.1-terra) · [Gemini structured outputs](https://aistudio.google.com/docs/structured-output)

Both adapters were tested with simulated HTTP responses. No paid request was made in this workspace. Demo mode costs **$0 in model fees**. See the [cost analysis](docs/cost-analysis.md) for live estimates and assumptions.

## Architecture

```mermaid
flowchart LR
  L[Learner] <--> N[Next.js and browser voice]
  N <--> A[FastAPI]
  A --> S[Safety and lifecycle]
  S --> O[Conversation orchestrator]
  O <--> M[Temporary session memory]
  O <--> P[Mock, OpenAI or Gemini]
  O --> C[Application-controlled consent]
  C --> N
  M --> F[Grounded reflection]
  F --> N
```

The web app uses Next.js App Router, React, strict TypeScript, Tailwind, a shadcn-style button primitive, Motion, Lucide, Zustand and Zod. The server uses FastAPI, Pydantic, HTTPX, async tasks and a single in-memory session repository. The network contract is defined in Pydantic and validated again with Zod.

| Folder | Contents |
| --- | --- |
| `frontend/` | Five routes, voice hooks, UI, contracts and Playwright/Vitest checks |
| `backend/` | API, session repository, providers, simulation rules and Pytest suite |
| `shared/fixtures/` | Eight synthetic classroom examples |
| `docs/` | Architecture diagrams, API, safety, costs and test evidence |
| `submission/` | One-page note, live demo and production materials |
| `.github/workflows/` | CI build, tests and dependency checks |

[Architecture diagrams](docs/architecture.md) · [API reference](docs/api-reference.md) · [Safety design](docs/safety-design.md) · [Reflection rubric](docs/evaluation-rubric.md)

## Test and record

Install `backend/requirements-dev.txt` into the same virtual environment. Run `python -m pytest -q`, `ruff check .`, and `ruff format --check .` from `backend`. From `frontend`, run:

```sh
npm test
npm run typecheck
npm run build
npx playwright install chromium
npm run e2e
```

Start both services before Playwright. The browser flow mocks recognition and playback events and calls the real local server. See the [testing report](docs/testing-report.md) for the separate native browser check and limitations. To capture a demo, follow the [storyboard](submission/demo-storyboard.md).

## Deployment

- **Local container build:** run `docker compose up --build` from the repository root with Compose v2.24 or newer. The default frontend points the browser to the published local API port.
- **Backend:** create a Render Docker web service from `backend/`, set its health check to `/api/health`, and run one instance and one worker. Set `CARESIM_ORIGINS` to the exact deployed frontend origin and provide a model key only if needed. The container honours `PORT`.
- **Frontend:** create a Next.js Vercel project with root `frontend/`. Configure `NEXT_PUBLIC_API_URL` as the backend's HTTPS URL followed by `/api`. Build and deploy after setting it. Microphone access requires a secure context on deployed origins.

The deployment configuration is provided. No public deployment was made or container server verified in this Windows workspace.

## Privacy and known limitations

Use fictional information only. The app keeps transcripts in server memory with expiration and explicit deletion. Browser speech recognition and enabled AI providers may process audio or text separately. Browser speech support varies by installed voice, permissions, version, and recognition service availability. Chromium-based browsers are a practical starting point. Use text input and captions if a voice API is unavailable.

Safety heuristics and model classifications can miss or misread cues. Feedback is formative and Margaret represents one fictional resident. Restarting the backend clears sessions. The next pilot steps are trainer review, target-device speech checks, live provider validation, and a shared session store if multi-replica deployment becomes necessary.

The fictional portrait was made with the built-in image generator. [Portrait asset and prompt](docs/portrait.md)

## Submission

[Three-minute product demo](submission/caresim-demo.mp4) · [One-page design note](submission/design-note.pdf) · [Submission checklist](submission/submission-checklist.md)
