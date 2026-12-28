# API reference

Interactive OpenAPI docs are at `http://localhost:8000/docs`. The API uses /api as a prefix. Session-scoped requests send `Authorization: Bearer <token>`. Identifiers and tokens are issued on creation. Errors use `{"error":{"code":"…","detail":"…"}}`.

| Method and route | Purpose |
| --- | --- |
| GET /health | Health and active provider mode |
| GET /scenarios | Fictional persona briefing metadata |
| POST /sessions | Create and open Margaret's session |
| GET /sessions/{id} | Restore authorized view |
| POST /sessions/{id}/turn | Submit a UUID `turn_id` and 1–600-character `text` |
| POST /sessions/{id}/speech | With offline recognition enabled, transcribe a short authenticated audio body to an editable draft |
| POST /sessions/{id}/pause | Interrupt roleplay |
| POST /sessions/{id}/resume | Resume an ordinary pause |
| POST /sessions/{id}/clarify?in_role=true | Resolve a safety clarification |
| POST /sessions/{id}/stop | Immediately lock roleplay and cancel an in-flight turn |
| POST /sessions/{id}/end | End and allow formative feedback |
| GET /sessions/{id}/feedback | Read feedback from a normally completed session |
| DELETE /sessions/{id} | Remove the session and invalidate pending work |

A repeated turn ID with the same text returns the current snapshot without appending another event. A repeated ID with different text or an overlapping ordinary turn returns 409. Unknown, expired and unauthorized identifiers share a 404 response.
