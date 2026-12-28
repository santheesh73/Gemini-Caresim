# CareSim AI verification

## Local checks

| Check | Result |
| --- | --- |
| Backend Ruff formatting and lint | Pass |
| Pytest | 15 cases covering consent, safety and session behaviour, including authorization and lockout for temporary microphone transcription |
| Frontend TypeScript and Next.js production build | Pass |
| Vitest | Two API client tests passed |
| Playwright Chromium against the real local services | Pass for keyboard entry, mock voice, text fallback, memory, pause/resume, refresh, feedback, deletion, manual stop, distress and mobile overflow |
| npm audit and pip-audit | No known vulnerabilities found in the checked dependency sets |
| One-page PDF | Page count and rendered layout checked |
| MP4 | Real app capture, 1360 × 900 H.264 video, AAC narration, 180.00 seconds |

## Audio and provider scope

The general browser suite supplies synthetic recognition results and intercepts synthesis. A separate headed Chrome test used the laptop’s physical Realtek microphone array and speakers. Chrome’s native recognition service had previously timed out, so the test used the optional offline recognizer configured on the local API. The computer played the fictional line acoustically. The real microphone produced the draft “we can leave the shower for today.” The test submitted it without a text correction. Chrome synthesized Margaret’s reply and an independent transcription of the speaker recording confirmed “Thank you for letting me decide. I'd like to leave the shower for today.” The verified take is in the MP4 at approximately 01:00–01:12.

To reproduce on this Windows device, install the optional local recognition packages and configure the model path in the running API. Install `soundcard==0.4.6` in the project environment and use `scripts/prepare-voice-test.ps1` to create the synthetic WAV. Set `CARESIM_TEST_LINE=../tmp/demo-capture/student-phrase-clear.wav` when running `scripts/record-physical-audio.py`. Then verify the captured speaker track with `scripts/verify-recorded-voice.py`. The test uses a separate Chrome profile and its temporary microphone permission.

OpenAI and Gemini were exercised with mocked HTTP responses. Tests include usage parsing and deterministic fallback for malformed output. No paid-provider endpoint or hosted deployment was verified.

## Performance scope

The production build generated the five application routes. No performance benchmarks or clinical validation were run. See the captured desktop and mobile screenshots in this folder.
