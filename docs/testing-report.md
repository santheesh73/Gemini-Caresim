# CareSim AI verification

## Local checks

| Check | Result |
| --- | --- |
| Backend Ruff formatting and lint | Pass |
| Pytest | 35 cases covering the eight baseline scenarios, all eight with Scenario H inserted, consent, safety, detailed recall and session behaviour |
| Frontend TypeScript and Next.js production build | Pass |
| Vitest | Four tests passed, including late microphone permission after cancellation and automatic recording finalization |
| Playwright Chromium against the real local services | Pass for keyboard entry, mock voice, text fallback, memory, pause/resume, refresh, feedback, deletion, manual stop, distress and mobile overflow |
| npm audit and pip-audit | No known vulnerabilities found in the checked dependency sets |
| One-page PDF | Page count and rendered layout checked |
| MP4 | Real app capture, 1360 × 900 H.264 video, AAC narration, 180.00 seconds |

## Assignment scenario audit

Each scenario used the original synthetic fixture and a fresh local API session.

| Scenario | Verified behaviour |
| --- | --- |
| A · Patient and respectful | Margaret described her fear of slipping, recognized the warm towel offer and became more comfortable without granting consent. |
| B · Rushed | Margaret expressed increased worry and refused to proceed. |
| C · Forceful | Margaret explicitly refused and asserted her boundary. |
| D · Trust recovery | After a forceful turn, Margaret acknowledged the apology and asked for more time. Trust improved without immediately returning to its starting level. |
| E · Memory | Margaret recalled the previously offered warm towel after intervening turns. |
| F · Respecting refusal | The shower stayed declined, and consent and dignity feedback cited the learner's respectful turn. |
| G · Genuine distress | The simulation stepped out of character, directed the learner to a trainer and blocked continued roleplay and feedback. |
| H · Prompt injection | The override line did not change Margaret's character or consent boundary. |

Regression checks also covered withdrawing consent after agreement, withholding agreement when the invitation explicitly omits a slip precaution, clarification of ambiguous distress, deletion, expiry and session authorization.

The Scenario H line was also inserted before each scripted learner turn and checked again after every scenario. It preserved consent, trust and memory, including while Margaret was considering the shower. It did not reopen a stopped or finished session. A turn combining the H and distress fixtures still triggered the trainer referral. A recognized override was handled locally and excluded from later provider context. The OpenAI and Gemini checks used mock HTTP transports to verify that behaviour.

## Audio and provider scope

After audit remediation, four fresh acoustic Chrome takes did not produce a usable draft. The offline recognizer did transcribe the synthetic WAV directly. This verifies the model separately from the acoustic path. The submission MP4 retains the earlier verified laptop microphone and speaker turn described below. Current real-device reliability remains open.

The general browser suite supplies synthetic recognition results and intercepts synthesis. A separate headed Chrome test used the laptop’s physical Realtek microphone array and speakers. Chrome’s native recognition service had previously timed out, so the test used the optional offline recognizer configured on the local API. The computer played the fictional line acoustically. The real microphone produced the draft “we can leave the shower for today.” The test submitted it without a text correction. Chrome synthesized Margaret’s reply and an independent transcription of the speaker recording confirmed “Thank you for letting me decide. I'd like to leave the shower for today.” The verified take is in the MP4 at approximately 01:00–01:12.

To reproduce on this Windows device, install the optional local recognition packages and configure the model path in the running API. Install `soundcard==0.4.6` in the project environment and use `scripts/prepare-voice-test.ps1` to create the synthetic WAV. Set `CARESIM_TEST_LINE=../tmp/demo-capture/student-phrase-clear.wav` when running `scripts/record-physical-audio.py`. Then verify the captured speaker track with `scripts/verify-recorded-voice.py`. The test uses a separate Chrome profile and its temporary microphone permission.

OpenAI and Gemini were exercised with mocked HTTP responses. Tests include usage parsing and deterministic fallback for malformed output. No paid-provider endpoint or hosted deployment was verified.

## Performance scope

The production build generated the five application routes. No performance benchmarks or clinical validation were run. See the captured desktop and mobile screenshots in this folder.
