# Demo storyboard

| Time | Actual application view | Action or evidence |
| --- | --- | --- |
| 0:00–0:15 | Landing | Product purpose and fictional portrait |
| 0:15–0:30 | Briefing | Student role, audio checks and safety |
| 0:30–1:00 | Session A | Opening, rush and refusal after force |
| 1:00–1:40 | Session A | Apology, towel offer and memory callback |
| 1:40–2:05 | Session A, then briefing | Accept refusal, complete and open a separate run |
| 2:05–2:30 | Session B and support | Synthetic distress, referral and safe exit |
| 2:30–2:50 | Session A reflection | Communication, consent, dignity and evidence |
| 2:50–3:00 | Session A usage | Zero demo inference cost and closing |

## Recording
Start the local services with `CARESIM_PROVIDER=mock`. Install the pinned Chromium with `npx playwright install chromium` from `frontend`. Run `node tests/record-demo.mjs` in that folder for a live browser capture. The program drives the actual UI with synthetic text and saves a silent WebM in `tmp/demo-capture`. The exported demo adds synthetic narration from the accompanying script. The recording does not capture live microphone input or browser speech output. For a human-voiced version, record the same sequence and demonstrate microphone permission, transcript review and live playback on your browser. Export at three minutes and keep the two sessions separately identified.

Synthetic inputs are in `shared/fixtures/scenarios.json`.
