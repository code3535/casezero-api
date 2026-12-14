# CaseZero – AI Mystery Game

CaseZero is a web-based detective game. The player investigates a fictional murder, collects clues, questions AI-powered suspects, asks for hints and names the culprit. The facts of the case live in the database, so the AI can play a character but cannot change the solution.

**Team:** Orkhan Ahmadov (backend, database, AI, monitoring) and Mahsun Alkhasov (frontend, integration). See [CONTRIBUTORS.md](CONTRIBUTORS.md).

## Tech stack
| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript (served by the backend) |
| Backend | Python, FastAPI |
| Database | SQLite via SQLAlchemy (tables with foreign keys and constraints) |
| AI | Google Gemini API (called only from the backend) |
| Monitoring | request and AI-call logging in the database, `/health`, Telegram bot alerts |
| Tests | pytest |

## Setup from scratch
Requires Python 3.10 or newer.

```bash
git clone https://github.com/code3535/casezero-api.git
cd casezero-api

python -m venv venv
# macOS / Linux:
source venv/bin/activate
# Windows:
venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env        # Windows: copy .env.example .env
# open .env and fill in GEMINI_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, JWT_SECRET

uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000/** for the game and **http://127.0.0.1:8000/docs** for the API documentation.

The database file `casezero.db` and the demo data are created automatically on first start.

### Demo accounts
| Role | Email | Password |
|---|---|---|
| Player | player@casezero.com | Player12345! |
| Admin | admin@casezero.com | Admin12345! (or `ADMIN_PASSWORD` from `.env`) |

New players can register on the login page.

### Getting the keys
- **Gemini key:** https://aistudio.google.com/apikey
- **Telegram:** talk to `@BotFather`, send `/newbot`, copy the token. Send any message to your bot, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `chat.id`. For a team channel, add the bot to the channel as an admin and use the channel id.

Without a Gemini key the game still works: suspects use their stored fallback answers.

## Run the tests
```bash
python -m pytest
```

## Measure the AI feature
```bash
python -m scripts.eval_ai     # writes docs/AI_EVALUATION.md
```

## Documentation
- [Use cases](docs/USE_CASES.md)
- [Monitoring and alerting](docs/MONITORING.md)
- [AI evaluation](docs/AI_EVALUATION.md) (created by the script above)
- [AI-use disclosure](docs/AI_DISCLOSURE.md)
- [Presentation plan](docs/DEMO_SCRIPT.md)

## Database tables
`users`, `cases`, `suspects`, `clues`, `player_progress`, `conversations`, `accusations`, `ai_calls`, `request_logs`.

## How the AI stays fair
1. The backend sends Gemini only the suspect's personality and the facts that suspect may know.
2. Every answer is checked: not empty, not too long, no confession, no culprit named, no copy of the secret solution, not out of character.
3. If the AI fails or an answer breaks a rule, the suspect's stored fallback answer is used.
4. Every AI call is logged (latency, fallback, error) and feeds the monitoring alerts.

## Earlier version
The mock-data Assignment 2 prototype is kept on the branch `assignment2-for-kamila`.
