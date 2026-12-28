# Architecture

```mermaid
flowchart LR
  L[Learner] --> W[Next.js]
  W <--> B[Browser speech recognition and synthesis]
  W --> A[FastAPI]
  A --> S[Safety gate]
  S -->|clear| O[Conversation orchestrator]
  S -->|pause or stop| W
  O <--> M[Session memory and events]
  O <--> P[Mock / OpenAI / Gemini adapter]
  O --> C[Consent and reply validator]
  C --> W
  M --> R[Deterministic reflection]
```

```mermaid
sequenceDiagram
  participant UI as Learner interface
  participant API as FastAPI orchestrator
  participant AI as Optional AI provider
  UI->>API: Authorized transcript with turn ID
  API->>API: Check lifecycle, local safety and duplicate
  API->>AI: Structured context classification
  API->>API: Resolve safety, behavior, memory and consent
  API->>AI: Optional constrained reaction
  API->>API: Validate and commit if still current
  API-->>UI: Resident caption and session state
  UI->>UI: Synthesize voice
```

```mermaid
stateDiagram-v2
  [*] --> Active
  Active --> Paused: learner or ambiguous cue
  Paused --> Active: normal resume or explicit clarification
  Active --> Completed: end
  Paused --> Completed: end after normal pause
  Active --> SafetyTerminated: stop or distress
  Paused --> SafetyTerminated: support requested
  Active --> Removed: delete or expire
  Paused --> Removed: delete or expire
  Completed --> Removed: delete or expire
  SafetyTerminated --> Removed: delete or expire
```

```mermaid
stateDiagram-v2
  [*] --> Refused: opening dialogue
  Refused --> Considering: respectful invitation and sufficient trust
  Considering --> Refused: pressure or accepted refusal
  Considering --> ConsentGranted: specific invitation with concerns addressed
  ConsentGranted --> ConsentWithdrawn: pressure, discomfort or stop in role
  ConsentWithdrawn --> [*]: decision holds for remainder of session
```

```mermaid
flowchart TD
  U[Manual stop or new utterance] --> D{Safety result}
  D -->|Clear| R[Continue roleplay]
  D -->|Uncertain| P[Pause and ask for clarification]
  D -->|Stop or distress| H[Lock roleplay and refer to trainer]
  D -->|Immediate danger| E[Add emergency-services advice]
  P -->|Speaking in role| R
  P -->|Need personal support| H
```

```mermaid
flowchart LR
  A[Completed session] --> B[Select grounded excerpts]
  B --> C[Communication, consent and dignity observations]
  B --> D[Pressure flags and behavioural timeline]
  C --> F[Reflection page]
  D --> F
```

Session handles and tokens are random and sent separately. The session token is scoped to a browser tab and the API excludes internal behaviour state. In-memory data requires a single process and replica. A pending asyncio task and a version counter enforce one in-flight turn per session and prevent stale commits after pause, stop, expiry or deletion. Session inactivity is measured from creation and the latest accepted interaction, with passive GET requests unable to prolong retention.
