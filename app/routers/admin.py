from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import ai, alerts, models, schemas
from app.database import get_db
from app.security import require_admin

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.get("/metrics")
def metrics(db: Session = Depends(get_db), admin: models.User = Depends(require_admin)):
    return {"simulate_ai_failure": ai.STATE["simulate_failure"], "metrics": alerts.compute_metrics(db)}


@router.post("/test-alert")
def test_alert(admin: models.User = Depends(require_admin)):
    sent = alerts.send_telegram("CaseZero test alert: Telegram is connected and working.")
    return {"telegram_sent": sent}


@router.post("/simulate-ai-failure")
def simulate_ai_failure(body: schemas.SimulateIn, admin: models.User = Depends(require_admin)):
    """Demo switch: makes every AI call fail so the fallback and the live alert can be shown."""
    ai.STATE["simulate_failure"] = body.enabled
    alerts.reset_cooldowns()
    return {"simulate_ai_failure": body.enabled}


@router.post("/check-alerts")
def check_alerts(db: Session = Depends(get_db), admin: models.User = Depends(require_admin)):
    return {"fired": alerts.check_and_alert(db)}
