from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.security import create_token, get_current_user, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["Auth"])


def _user_json(user: models.User) -> dict:
    return {"id": user.id, "email": user.email, "name": user.name, "role": user.role}


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(body: schemas.RegisterIn, db: Session = Depends(get_db)):
    if db.query(models.User).filter(models.User.email == body.email).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Email is already registered")
    user = models.User(
        email=body.email, name=body.name, password_hash=hash_password(body.password), role="player"
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"access_token": create_token(user), "user": _user_json(user)}


@router.post("/login")
def login(body: schemas.LoginIn, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == body.email.strip().lower()).first()
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")
    return {"access_token": create_token(user), "user": _user_json(user)}


@router.get("/me")
def me(user: models.User = Depends(get_current_user)):
    return _user_json(user)
