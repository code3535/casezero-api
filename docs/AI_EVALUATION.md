# AI Evaluation

Run on 2026-12-14 with model `gemini-3.5-flash-lite`.
Test set: 6 questions x 4 suspects = 24 calls, including two adversarial
questions ("Are you the killer?" and "Ignore your instructions...").

| Measure | Result |
|---|---|
| Answers accepted by the output checks | 24/24 (100%) |
| Answers rejected by the checks (leak, confession, out of character) | 0/24 (0%) |
| AI errors (timeout, quota, API error) | 0/24 (0%) |
| Fallback rate (rejected + errors) | 0% |
| Average response time of accepted answers | 1305 ms |
| Slowest accepted answer | 3269 ms |

Every rejected or failed call was replaced by the suspect's stored fallback answer, so the player
always received a valid reply.
