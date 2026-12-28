# Safety and privacy design

Safety assessment operates on text. It uses explicit stop and distress patterns plus optional contextual classification, and it cannot infer a learner's condition from vocal characteristics. An ambiguous signal receives an out-of-character clarification. Ordinary resume cannot bypass clarification or safety termination. The existing session is never advanced by a support turn. Emergency guidance asks learners in immediate danger to call their local emergency services. [NIMH guidance on suicide prevention and immediate support](https://www.nimh.nih.gov/health/topics/suicide-prevention)

A manual stop immediately interrupts microphone recognition and browser playback and independently sends a stop to the backend. Normal playback and recognition do not overlap. Provider tasks are cancelled server-side and their results are invalidated, though an upstream service may already have received the request. Distress text is not appended to the roleplay transcript when an intervention fires.

The demo accepts fictional material only. The server has a 600-character turn limit, bounded body length, a 30-turn limit, restricted CORS, per-client IP request limits, and random bearer tokens. Access logs are disabled in run commands. Do not configure an external reverse proxy to log Authorization headers or request bodies. Browser speech recognition and optional AI providers may process content according to their terms. OpenAI requests set `store: false`, which does not describe upstream retention policy. Refresh restores a tab token when storage is available. Expiry or backend restart removes the server copy.

Safety detection can produce misses and false positives, especially under ASR errors or when a person describes distress indirectly. Margaret is fictional. Educator supervision and evaluation are needed before classroom rollout.

With optional offline recognition enabled, the application sends short microphone clips to the configured CareSim API. That API limits the upload and decoded audio and transcribes it in memory. The resulting draft only enters the conversation when the learner sends it.
