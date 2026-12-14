"""Monitoring: metrics, thresholds and Telegram alerts."""
import logging
import os
import time
from datetime import timedelta

import httpx
from sqlalchemy import func
from sqlalchemy.orm import Session

from app import models
from app.models import utcnow

log = logging.getLogger("casezero.alerts")

COOLDOWN_SECONDS = 120
_last_sent: dict[str, float] = {}


def reset_cooldowns() -> None:
    _last_sent.clear()


def send_telegram(text: str) -> bool:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        log.warning("Telegram is not configured; alert not sent: %s", text)
        return False
    try:
        response = httpx.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": text},
            timeout=10,
        )
        return response.status_code == 200
    except httpx.HTTPError as exc:
        log.warning("Telegram request failed: %s", exc)
        return False


def compute_metrics(db: Session) -> list[dict]:
    now = utcnow()
    five_min_ago = now - timedelta(minutes=5)
    day_ago = now - timedelta(hours=24)

    # 1. SYSTEM: average response time of normal API requests (AI routes measured separately)
    avg_ms, count = (
        db.query(func.avg(models.RequestLog.duration_ms), func.count(models.RequestLog.id))
        .filter(models.RequestLog.created_at >= five_min_ago)
        .filter(~models.RequestLog.path.like("/api/ask%"))
        .filter(~models.RequestLog.path.like("/api/hint%"))
        .filter(~models.RequestLog.path.like("/api/admin%"))
        .one()
    )
    response_value = round(float(avg_ms), 1) if (avg_ms is not None and count >= 5) else None

    # 2. AI: how many AI calls had to use the fallback in the last 5 minutes
    fallbacks = (
        db.query(func.count(models.AICall.id))
        .filter(models.AICall.created_at >= five_min_ago)
        .filter(models.AICall.used_fallback.is_(True))
        .scalar()
    )

    # 3. BUSINESS: share of wrong accusations in the last 24 hours
    total_acc = (
        db.query(func.count(models.Accusation.id))
        .filter(models.Accusation.created_at >= day_ago)
        .scalar()
    )
    wrong_acc = (
        db.query(func.count(models.Accusation.id))
        .filter(models.Accusation.created_at >= day_ago)
        .filter(models.Accusation.correct.is_(False))
        .scalar()
    )
    wrong_rate = round(wrong_acc / total_acc, 2) if total_acc >= 10 else None

    return [
        {
            "name": "avg_response_time_ms",
            "category": "system",
            "value": response_value,
            "threshold": 2000,
            "threshold_text": "above 2000 ms (5-minute average)",
            "breached": response_value is not None and response_value > 2000,
            "reason": "Pages slower than 2 seconds make players leave the game.",
            "response": "1) Open /health. 2) Check the backend log for slow endpoints. 3) Restart the backend if the database is locked.",
        },
        {
            "name": "ai_fallbacks_5min",
            "category": "ai",
            "value": fallbacks,
            "threshold": 3,
            "threshold_text": "3 or more in 5 minutes",
            "breached": fallbacks >= 3,
            "reason": "Repeated fallbacks mean the AI service is failing or its answers keep failing our checks.",
            "response": "1) Check the ai_calls table for the error text. 2) Check the Gemini key and quota. 3) Players keep playing on canned answers meanwhile.",
        },
        {
            "name": "wrong_accusation_rate_24h",
            "category": "business",
            "value": wrong_rate,
            "threshold": 0.8,
            "threshold_text": "above 80% (needs at least 10 accusations)",
            "breached": wrong_rate is not None and wrong_rate > 0.8,
            "reason": "If almost everyone accuses the wrong person, the case may be unfair or too hard.",
            "response": "1) Review the clues and suspect knowledge in the database. 2) Make a clue easier to find. 3) Re-test the case.",
        },
    ]


def format_alert(metric: dict) -> str:
    return (
        f"CaseZero ALERT: {metric['name']} ({metric['category']})\n"
        f"Value: {metric['value']}\n"
        f"Threshold: {metric['threshold_text']}\n"
        f"Why it matters: {metric['reason']}\n"
        f"What to do: {metric['response']}\n"
        f"Time (UTC): {utcnow().strftime('%Y-%m-%d %H:%M:%S')}"
    )


def check_and_alert(db: Session) -> list[dict]:
    """Send one Telegram message per breached metric (with a cooldown). Returns what fired."""
    fired = []
    for metric in compute_metrics(db):
        if not metric["breached"]:
            continue
        last = _last_sent.get(metric["name"], 0)
        if time.time() - last < COOLDOWN_SECONDS:
            continue
        sent = send_telegram(format_alert(metric))
        _last_sent[metric["name"]] = time.time()
        fired.append({"metric": metric["name"], "value": metric["value"], "telegram_sent": sent})
    return fired
