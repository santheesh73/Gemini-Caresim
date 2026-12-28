# CareSim AI — Design note

**Objective.** Give healthcare students a low-stakes way to practise listening, consent and dignity with Margaret, a fictional 82-year-old resident who is reluctant to shower.

## Conversation and voice
Next.js provides a briefing, microphone control, editable transcript, captions and reflection. Browser speech recognition transcribes one turn at a time. Browser speech synthesis reads replies and support messages aloud when available. A text fallback covers permission, service and browser failures. The app does not record audio.

## Memory, behaviour and autonomy
FastAPI retains recent turns, a bounded list of choices and commitments, reported concerns, and structured behaviour and consent events. Pressure increases resistance. Apology and patient listening can restore trust gradually. The server owns all consent transitions and wording. Margaret can refuse, reconsider or explicitly withdraw; accepting a refusal counts as a positive outcome. OpenAI and Gemini can provide structured context classification and a tightly constrained resident reaction. Rule-based demo mode runs without a model key.

## Safety and privacy
A text safety gate runs before roleplay, with deterministic stop cues and optional model classification. A safety stop interrupts playback and invalidates the server turn. Ambiguous text can pause for clarification. Genuine distress locks the session and directs the learner to a trainer or supervisor, without showing feedback. Sessions expire in server memory and can be deleted. Use fictional text only. Browser speech and enabled AI providers may process content.

## Limitations and next steps
Speech recognition and voice availability vary. The simulator can miss distress or interrupt harmless dialogue. Feedback is formative and the persona represents one fictional resident. Pilot with an educator, check microphone and playback on target devices, and evaluate missed and false safety triggers before broader use. Shared storage would be needed for multiple API replicas.

## Cost per session
Demo mode uses zero model calls and costs $0 in model fees. The app uses no separately billed speech API. Live estimates use reported input and output tokens times configured per-million rates. Paid inference and hosting were not measured in this submission.
