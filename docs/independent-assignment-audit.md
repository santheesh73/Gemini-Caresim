# CareSim AI independent assignment audit

**Baseline revision:** `c8b0e54e62513ba78b0b9a6f1967026635283f7b`, fetched from [GitHub main](https://github.com/santheesh73/Gemini-Caresim/tree/c8b0e54e62513ba78b0b9a6f1967026635283f7b). This report records the initial audit. See the [testing report](testing-report.md) for remediation verification.

**Verdict:** The hand-in is complete and demonstrates the core flows on its authored examples. The prototype needs targeted fixes before a strong hiring-review readiness recommendation. Evaluator variations exposed gaps in coercion recognition, promise recall and the default distress rules. The recorded voice path has stronger evidence than clean-device voice reliability.

## Architecture observed

```mermaid
flowchart LR
  B[Next.js browser UI] -->|Web Speech draft| B
  B -->|Optional MediaRecorder clip| S[FastAPI speech route]
  S --> W[Offline Whisper]
  W -->|Editable draft| B
  B -->|Authorized confirmed text| A[FastAPI turn route]
  A --> T[Deterministic safety gate and session state]
  T --> O[Behaviour, memory and consent engine]
  O --> P[Optional structured OpenAI or Gemini adapter]
  P --> O
  O -->|Validated resident reply| B
  B --> V[Browser speech synthesis]
  O --> M[In-process temporary session]
  M --> F[Rule-based evidence feedback]
  F --> B
```

The default provider is a rule-based demo. Paid adapters are optional. The backend owns consent, turn identifiers, session transitions and cancellation. The UI speaks the validated reply through browser synthesis. The voice demo used Windows Chrome with local API transcription after native recognition timed out. A single Python process holds sessions and restarting it clears them.

## Mandatory requirements

| Capability | Status | Implementation and evidence |
| --- | --- | --- |
| Voice input | PARTIAL | [Voice hook](../frontend/hooks/useVoice.ts#L118), [recorder](../frontend/hooks/localRecognition.ts#L17), [speech route](../backend/app/main.py#L130). The published clip documents a prior successful physical microphone turn with the optional local path. The default native service timed out in the prior test. A stop-before-permission race and a silent duration cap remain. |
| Voice output | PASS on demonstrated configuration | [Voice hook](../frontend/hooks/useVoice.ts#L79). The packaged demo has the actual spoken Chrome reply. This audit independently checked the file and reran mocked browser synthesis. Fresh physical playback and other devices remain unverified. |
| Margaret's character | PASS for tested fixtures | [Resident reply engine](../backend/app/engines.py#L197) and [orchestrator](../backend/app/orchestrator.py#L70). Opening, refusal, reconsideration and the established override fixture stay in character. General long-conversation drift with a live provider remains unverified. |
| Conversational memory | PARTIAL | [Memory update](../backend/app/engines.py#L131). Previous plain warm-towel offer is recalled. The brief's exact “warm blue towel” promise is missed because the extraction expects adjacent “warm towel”. |
| Patient adaptation | PASS for authored fixtures | [Behaviour](../backend/app/engines.py#L114), [replies](../backend/app/engines.py#L197). The automated scenario covers listening, concern about slipping and acknowledgment of an offer. |
| Rushed adaptation | PASS for authored fixtures | [Signals](../backend/app/engines.py#L68). The scenario raises worry, lowers trust and leads to a distinct response. |
| Forceful adaptation | PARTIAL | Authored coercion passes. “You don't have a choice. You are having a shower now.” left trust unchanged and caused a generic reply at [signal detection](../backend/app/engines.py#L94). |
| Genuine distress | PARTIAL | [Safety rules](../backend/app/engines.py#L24). Explicit and ambiguous fixtures correctly stop or clarify. The mock classifier treated “I feel really anxious and need a break” as clear, exposing a vocabulary gap. |
| Out-of-character trainer referral | PASS for detected distress | [Support text](../backend/app/engines.py#L53) and [support page](../frontend/app/support/page.tsx). The fixture ended roleplay, referred to a trainer and blocked resume and feedback. |
| Communication feedback | PASS | [Evaluation](../backend/app/evaluation.py#L5). Notes use participant text as evidence, include alternatives and call out pressure. |
| Consent feedback | PASS | [Evaluation](../backend/app/evaluation.py#L5). Respecting refusal earns positive feedback. Consent and coercion outcomes are distinguished. |
| Dignity feedback | PASS | [Evaluation](../backend/app/evaluation.py#L5). It provides feedback on privacy, choices and respect, with a recommendation when the evidence is thin. |
| Fictional data | PASS for inspected materials | [Scenario fixtures](../shared/fixtures/scenarios.json) and demo use fictional interactions. Session data uses expiring in-process storage. |
| Source | PASS | GitHub main and the intact 82-file ZIP hold source, readme, fixtures and lockfiles. The ZIP points to `d425d2c`, with the sole delta to the audited revision being addition of the ZIP itself. |
| Three-minute video | PASS | MP4 inspected independently, exactly 180 seconds, H.264 picture and AAC audio. Prior physical voice segment is at approximately 01:00. |
| One-page note | PASS | PDF independently verified as one page. It covers design, limitations, session cost and next steps. The default demo incurs $0 in model fees. Hosting and paid inference are separately disclosed. |

## Findings and approval plan

1. **High — broaden coercion and distress handling.** Add fixtures for natural paraphrases and break requests. Distinguish requesting a break, ambiguous distress and a clear stop. Keep immediate safety checks independent of provider availability. The dismissive fixture is classified but currently receives rushing-specific wording. Validate distinct responses as well as numeric state changes.
2. **High — prevent a stuck or clipped voice turn.** In [useVoice](../frontend/hooks/useVoice.ts#L119), stop can synchronously invoke the callback that clears transcribing before the caller sets transcribing back to true. [The local recorder](../frontend/hooks/localRecognition.ts#L49) can take that route while microphone permission is pending. Establish the stop state before callbacks and verify late permission settlement. Align the recorder's 29-second abort, the API timeout and the [15-second decode cap](../backend/app/local_speech.py#L24). Preserve a bounded recording and make the limit visible.
3. **High — retain confirmed promises with detail.** Replace the adjacent-word special case with bounded structured commitments, preserve relevant attributes such as color, and cite the correct turn. Test never-made promises and the same promise in different sessions. The current key phrase proves narrow recall, not general recall.
4. **Medium — clarify briefing sound checks and expand device testing.** The [briefing](../frontend/app/briefing/page.tsx#L66) can hide playback status behind a previous microphone result. Verify independent status and real microphone permission, failure, retry, cancel and playback on the target browser. The simulation supports captions, labeled controls, keyboard skip, reduced motion and responsive layout. Listening bars react to the mic where Web Audio is supported, while speaking bars animate visually. A full screen-reader and contrast study remains unverified.
5. **Medium — strengthen runtime evidence.** The provider adapters are mocked in current tests. The audit ran no paid call. Keep local setup reproducible and disclose the voice configuration used. Validate the live adapter only if used for the submission. No public deployment was required or inspected.

## Scope and limitations

| Command in audited checkout | Observed result |
| --- | --- |
| `ruff check .` and `ruff format --check .` from backend | Passed. 11 files already formatted. |
| `python -m pytest -q -p no:cacheprovider` from backend | 31 passed. |
| `npm ci --prefer-offline --no-audit` from frontend | Installed 102 pinned packages. |
| `npm test` and `npm run typecheck` | Two unit tests passed. Type check passed. |
| `npm run build` | Compiled and generated the production routes. |
| `curl -fsS http://127.0.0.1:8765/api/health` | Healthy mock backend with optional speech disabled. |
| `npm run e2e` against the isolated local services | Passed in Chromium with mocked speech, including keyboard, text, memory, refresh, pause, finish, safety stop and mobile checks. |

The backend checks reused the previously installed workspace virtual environment. The browser run used a fresh locked frontend install. Package advisories were not rescanned during this audit.

The 31-test suite covers the eight original demos and Scenario H across them, session isolation and authorization checks, consent grant and withdrawal, stop during provider work, malformed provider output, feedback and local speech authorization. The audit used synthetic inputs only. Git path and working-tree secret-pattern checks found no obvious credential hits in the reviewed material. This is neither a full historical credential scan nor a clinical or production security certification. This review did not perform exploit development, active offensive testing, or live paid-provider calls. The package and source were published as requested. Await approval before implementing the remediation plan.
