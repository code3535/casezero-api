# Monitoring and Alerting

Every API request and every AI call is written to the database (`request_logs`, `ai_calls`).
The metrics are computed from those tables and checked every 30 seconds, and right after each AI call.
When a metric crosses its threshold, the backend sends a Telegram message (limited to one per metric every 2 minutes).

| Category | Metric | Alert when | Why this threshold |
|---|---|---|---|
| System | Average response time of normal API requests | above 2000 ms over 5 minutes | Pages slower than 2 seconds make players leave the game. |
| AI | AI calls that used the fallback | 3 or more in 5 minutes | Repeated fallbacks mean Gemini is failing or its answers keep breaking our checks. |
| Business | Share of wrong accusations | above 80% in 24 hours (at least 10 accusations) | If almost everyone accuses the wrong person, the case may be unfair or too hard. |

## Alert message format
```
CaseZero ALERT: ai_fallbacks_5min (ai)
Value: 3
Threshold: 3 or more in 5 minutes
Why it matters: ...
What to do: ...
Time (UTC): ...
```

## Response steps
**Slow responses**
1. Open `/health` to confirm the database answers.
2. Look at the backend log for the slowest endpoints.
3. Restart the backend if the database is locked.

**AI fallbacks**
1. Read the `error` column in `ai_calls` (quota, timeout, or "rejected: ...").
2. Check the Gemini key and quota.
3. Players keep playing on the stored answers meanwhile; nothing breaks.

**Wrong-accusation rate**
1. Review the clues and suspect knowledge in the database.
2. Make a clue easier to find or the hint stronger.
3. Re-test the case end to end.

## Live demo of the alert
Log in as admin, click **Simulate AI failure: ON**, ask three questions to any suspect. The answers switch to the standard fallback answers, the third call pushes `ai_fallbacks_5min` to 3 and the Telegram message arrives. Switch the simulation OFF afterwards.
