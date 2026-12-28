# Cost and usage

Demo mode has 0 provider calls and $0 in model fees. Browser speech introduces no separately billed API in the application. Hosting, network and any browser-vendor costs are separate.

For a live model, configure input and output USD rates per million tokens from the vendor's current pricing. Estimated model cost = input tokens × input rate / 1,000,000 + output tokens × output rate / 1,000,000. The backend tracks calls, tokens and session duration. An unconfigured rate or incomplete usage prevents a live cost estimate. There was no paid-provider session in this environment.

Illustrative arithmetic only: 5,000 input tokens at $1 per million and 400 output tokens at $3 per million would total $0.0062 in model fees. These are hypothetical rates, and usage depends on the provider and conversation. [OpenAI pricing](https://openai.com/api/pricing/) · [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing)
