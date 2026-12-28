# CareSim AI verification

## Local checks

| Check | Result |
| --- | --- |
| Backend Ruff formatting and lint | Pass |
| Pytest | 14 cases covering words and context, behaviour bounds and recovery, consent grant and withdrawal, authorization, memory, duplicate handling, feedback, deletion, expiry, clarification and stop during generation |
| Frontend TypeScript and Next.js production build | Pass |
| Vitest | Two API client tests passed |
| Playwright Chromium against the real local services | Pass for keyboard entry, mock voice, text fallback, memory, pause/resume, refresh, feedback, deletion, manual stop, distress and mobile overflow |
| npm audit and pip-audit | No known vulnerabilities found in the checked dependency sets |
| One-page PDF | Page count and rendered layout checked |
| MP4 | Real app capture, 1360 × 900 H.264 video, AAC narration, 180.00 seconds |

## Audio and provider scope

The automated browser suite supplies synthetic recognition results and intercepts synthesis. It confirms that the UI reviews transcripts, queues speech and cancels playback. In a separate unmocked Chromium check, native microphone permissions and media capture succeeded with a virtual input device. The headless browser exposed zero synthesis voices and had no successful speech-recognition result. Hardware microphone input and audible browser playback therefore remain unverified. The MP4 uses separately synthesized narration over recorded browser interaction.

OpenAI and Gemini were exercised with mocked HTTP responses. Tests include usage parsing and deterministic fallback for malformed output. No paid-provider endpoint or hosted deployment was verified.

## Performance scope

The production build generated the five application routes. No performance benchmarks or clinical validation were run. See the captured desktop and mobile screenshots in this folder.
