from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import ai, alerts, models, schemas
from app.database import get_db
from app.models import utcnow
from app.security import get_current_user

router = APIRouter(prefix="/api", tags=["Game"])

AI_HOURLY_LIMIT = 60


# ------------------------------------------------------------------ helpers
def _case(db: Session) -> models.Case:
    case = db.query(models.Case).first()
    if case is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No case available")
    return case


def _culprit(db: Session, case: models.Case) -> models.Suspect:
    return (
        db.query(models.Suspect)
        .filter(models.Suspect.case_id == case.id, models.Suspect.is_culprit.is_(True))
        .one()
    )


def _clue_json(clue: models.Clue) -> dict:
    return {
        "id": clue.id,
        "title": clue.title,
        "description": clue.description,
        "found_at": clue.found_at,
    }


def _discovered(db: Session, user: models.User) -> list[models.Clue]:
    return (
        db.query(models.Clue)
        .join(models.PlayerProgress, models.PlayerProgress.clue_id == models.Clue.id)
        .filter(models.PlayerProgress.user_id == user.id)
        .order_by(models.PlayerProgress.id)
        .all()
    )


def _enforce_ai_limit(db: Session, user: models.User) -> None:
    since = utcnow() - timedelta(hours=1)
    used = (
        db.query(models.AICall)
        .filter(models.AICall.user_id == user.id, models.AICall.created_at >= since)
        .count()
    )
    if used >= AI_HOURLY_LIMIT:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "AI request limit reached for this hour")


# --------------------------------------------------------------- case board
@router.get("/case")
def get_case(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    case = _case(db)
    return {
        "id": case.id,
        "title": case.title,
        "description": case.description,
        "location": case.location,
        "status": case.status,
    }


@router.get("/suspects")
def get_suspects(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    suspects = db.query(models.Suspect).order_by(models.Suspect.id).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "occupation": s.occupation,
            "description": s.description,
            "alibi": s.alibi,
        }
        for s in suspects
    ]


@router.get("/locations")
def get_locations(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    rows = db.query(models.Clue.found_at).distinct().order_by(models.Clue.id).all()
    return [r[0] for r in rows]


@router.get("/clues/discovered")
def discovered_clues(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    return [_clue_json(c) for c in _discovered(db, user)]


# ------------------------------------------------------------- investigate
@router.post("/investigate")
def investigate(
    body: schemas.InvestigateIn,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    location = body.location.strip().lower()
    found_ids = {c.id for c in _discovered(db, user)}
    clues = db.query(models.Clue).order_by(models.Clue.id).all()
    at_location = [c for c in clues if c.found_at.lower() == location]
    if not at_location:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown location")
    for clue in at_location:
        if clue.id not in found_ids:
            db.add(models.PlayerProgress(user_id=user.id, clue_id=clue.id))
            db.commit()
            return {"message": "New clue discovered!", "clue": _clue_json(clue)}
    return {"message": "No new clues found at this location.", "clue": None}


# ---------------------------------------------------------------------- AI
@router.post("/ask")
def ask_suspect(
    body: schemas.AskIn,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    suspect = db.get(models.Suspect, body.suspect_id)
    if suspect is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Suspect not found")
    _enforce_ai_limit(db, user)
    case = _case(db)
    answer, used_fallback, _error = ai.answer_question(
        db, user.id, suspect, body.question, case, _culprit(db, case)
    )
    db.add(
        models.Conversation(
            user_id=user.id,
            suspect_id=suspect.id,
            question=body.question,
            answer=answer,
            used_fallback=used_fallback,
        )
    )
    db.commit()
    alerts.check_and_alert(db)  # fires immediately if this call pushed a metric over its threshold
    return {
        "suspect_id": suspect.id,
        "suspect_name": suspect.name,
        "question": body.question,
        "answer": answer,
        "used_fallback": used_fallback,
    }


@router.get("/conversations/{suspect_id}")
def conversation_history(
    suspect_id: int,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    rows = (
        db.query(models.Conversation)
        .filter(models.Conversation.user_id == user.id, models.Conversation.suspect_id == suspect_id)
        .order_by(models.Conversation.id)
        .all()
    )
    return [{"question": r.question, "answer": r.answer} for r in rows]


@router.post("/hint")
def hint(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    _enforce_ai_limit(db, user)
    case = _case(db)
    found = _discovered(db, user)
    found_ids = {c.id for c in found}
    remaining = [c for c in db.query(models.Clue).order_by(models.Clue.id).all() if c.id not in found_ids]
    text, used_fallback, _error = ai.give_hint(
        db,
        user.id,
        case,
        _culprit(db, case),
        [c.title for c in found],
        remaining[0].found_at if remaining else None,
    )
    alerts.check_and_alert(db)
    return {"hint": text, "used_fallback": used_fallback}


# ---------------------------------------------------------------- accusation
@router.post("/accuse")
def accuse(
    body: schemas.AccuseIn,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    suspect = db.get(models.Suspect, body.suspect_id)
    if suspect is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Suspect not found")
    case = _case(db)

    wrong_before = (
        db.query(models.Accusation)
        .filter(models.Accusation.user_id == user.id, models.Accusation.correct.is_(False))
        .count()
    )
    hints_used = (
        db.query(models.AICall)
        .filter(models.AICall.user_id == user.id, models.AICall.kind == "hint")
        .count()
    )
    questions = db.query(models.Conversation).filter(models.Conversation.user_id == user.id).count()

    correct = bool(suspect.is_culprit)
    score = max(0, 100 - 10 * wrong_before - 5 * hints_used - questions) if correct else 0
    db.add(
        models.Accusation(
            user_id=user.id, case_id=case.id, suspect_id=suspect.id, correct=correct, score=score
        )
    )
    db.commit()

    if correct:
        return {
            "correct": True,
            "message": "Congratulations! You solved the case!",
            "suspect": suspect.name,
            "motive": case.solution_motive,
            "explanation": case.solution_explanation,
            "score": score,
        }
    return {
        "correct": False,
        "message": "Incorrect accusation! The real culprit is still out there. Keep investigating.",
        "score": 0,
    }


@router.get("/history")
def history(db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    rows = (
        db.query(models.Accusation, models.Suspect)
        .join(models.Suspect, models.Suspect.id == models.Accusation.suspect_id)
        .filter(models.Accusation.user_id == user.id)
        .order_by(models.Accusation.id.desc())
        .all()
    )
    return [
        {
            "suspect": s.name,
            "correct": a.correct,
            "score": a.score,
            "date": a.created_at.strftime("%Y-%m-%d %H:%M"),
        }
        for a, s in rows
    ]
