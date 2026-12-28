# Demo storyboard

| Time | Actual application view | Action or evidence |
| --- | --- | --- |
| 0:00–0:15 | Landing | Product purpose and fictional portrait |
| 0:15–0:30 | Briefing | Student role, audio checks and safety |
| 0:30–1:00 | Session A | Opening, rush and refusal after force |
| 1:00–1:40 | Verified voice check, then Session A | Physical microphone draft and Margaret's captured speech, followed by the towel memory callback |
| 1:40–2:05 | Session A, then briefing | Accept refusal, complete and open a separate run |
| 2:05–2:30 | Session B and support | Synthetic distress, referral and safe exit |
| 2:30–2:50 | Session A reflection | Communication, consent, dignity and evidence |
| 2:50–3:00 | Session A usage | Zero demo inference cost and closing |

## Recording
Start the local services with `CARESIM_PROVIDER=mock`. Install the pinned Chromium with `npx playwright install chromium` from `frontend`. Run `node tests/record-demo.mjs` in that folder to capture the main chapters with fictional text. Export the main cut with the accompanying narration. The finished submission inserts a verified Chrome microphone-to-reply turn at 01:00 and preserves the three-minute runtime.

The live chapter was made with the laptop’s physical microphone and speakers. The test played a synthetic student line acoustically, recorded it through Chrome, sent the locally transcribed draft, and independently checked Margaret’s words in the actual speaker output. See the testing report for the reproduction steps.

Synthetic inputs are in `shared/fixtures/scenarios.json`.
