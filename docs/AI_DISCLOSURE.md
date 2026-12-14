# AI-Use Disclosure – CaseZero (CSCI 3509, Group 1)

**Team:** Orkhan Ahmadov, Mahsun Alkhasov

| AI tool | Where we used it | How we checked the output |
|---|---|---|
| Claude (Anthropic) | Planning the project against the rubric; generating and revising the code for the database models, authentication, AI service, monitoring/alerting, frontend and tests; drafting the use cases and monitoring documents. | We ran the project locally, ran the automated test suite (`pytest`), read the code to understand it, tested every use case by hand in the browser, and edited what did not match our design. |
| Google Gemini API (inside the product) | Generates the suspects' in-character answers and the hints during gameplay. | Every AI output passes rule checks (no confession, no culprit name, no leaked solution, not out of character). If a check fails or the API fails, a stored fallback answer is used. We measured the feature on a 24-question test set (`docs/AI_EVALUATION.md`). |

**Our own work:** project idea and design, case content (suspects, clues, solution), choosing thresholds and reasons for the alerts, creating the Telegram bot and API keys, testing, and the presentation.

*Edit this page so it matches exactly how you used each tool before submitting.*
