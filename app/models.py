from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)

from app.database import Base


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('player', 'admin')", name="ck_user_role"),)

    id = Column(Integer, primary_key=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    name = Column(String(50), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(10), nullable=False, default="player")
    created_at = Column(DateTime, nullable=False, default=utcnow)


class Case(Base):
    __tablename__ = "cases"

    id = Column(Integer, primary_key=True)
    title = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    location = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False, default="active")
    # secret solution: never sent to the player before a correct accusation
    solution_motive = Column(Text, nullable=False)
    solution_explanation = Column(Text, nullable=False)


class Suspect(Base):
    __tablename__ = "suspects"

    id = Column(Integer, primary_key=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    name = Column(String(100), nullable=False)
    occupation = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    alibi = Column(Text, nullable=False)
    persona = Column(Text, nullable=False)  # how the AI should speak
    knowledge = Column(Text, nullable=False)  # facts this suspect is allowed to know
    fallback_answer = Column(Text, nullable=False)  # used when the AI fails
    is_culprit = Column(Boolean, nullable=False, default=False)


class Clue(Base):
    __tablename__ = "clues"

    id = Column(Integer, primary_key=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    title = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    found_at = Column(String(100), nullable=False)


class PlayerProgress(Base):
    """Which clues each player has discovered."""

    __tablename__ = "player_progress"
    __table_args__ = (UniqueConstraint("user_id", "clue_id", name="uq_user_clue"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    clue_id = Column(Integer, ForeignKey("clues.id"), nullable=False)
    discovered_at = Column(DateTime, nullable=False, default=utcnow)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    suspect_id = Column(Integer, ForeignKey("suspects.id"), nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    used_fallback = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)


class Accusation(Base):
    __tablename__ = "accusations"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    suspect_id = Column(Integer, ForeignKey("suspects.id"), nullable=False)
    correct = Column(Boolean, nullable=False)
    score = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=utcnow)


class AICall(Base):
    """One row per AI request. Feeds the AI monitoring metrics."""

    __tablename__ = "ai_calls"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    kind = Column(String(20), nullable=False)  # "answer" or "hint"
    latency_ms = Column(Integer, nullable=False)
    used_fallback = Column(Boolean, nullable=False)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utcnow, index=True)


class RequestLog(Base):
    """One row per API request. Feeds the response-time metric."""

    __tablename__ = "request_logs"

    id = Column(Integer, primary_key=True)
    path = Column(String(200), nullable=False)
    status_code = Column(Integer, nullable=False)
    duration_ms = Column(Integer, nullable=False)
    created_at = Column(DateTime, nullable=False, default=utcnow, index=True)
