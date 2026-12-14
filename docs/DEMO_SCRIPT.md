# 10-minute presentation plan (both members speak)

| Time | Who | What | Show live |
|---|---|---|---|
| 0:00-1:00 | Orkhan | Problem: scripted mystery games are repetitive; our idea | - |
| 1:00-2:30 | Mahsun | The 6 use cases | Slide with actor / goal / error path |
| 2:30-4:00 | Orkhan | System: frontend, FastAPI backend, SQLite tables, login and roles, tests | Tables (DB viewer) and `pytest` passing |
| 4:00-5:30 | Orkhan | AI feature: why Gemini + stored facts, output checks, fallback, evaluation numbers | `docs/AI_EVALUATION.md` |
| 5:30-7:00 | Mahsun | Monitoring: 3 metrics, thresholds, response steps | Admin panel metrics |
| 7:00-9:30 | Mahsun + Orkhan | LIVE DEMO: register, investigate, ask a suspect, hint, then simulate AI failure, ask 3 questions, Telegram alert arrives on the phone, accuse | Phone on screen |
| 9:30-10:00 | Both | Wrap-up and what we learned | - |

Before the demo: reset the database (delete `casezero.db`), start the server, keep Telegram open, simulation OFF, one browser only.
