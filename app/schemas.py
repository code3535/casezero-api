import re

from pydantic import BaseModel, Field, field_validator

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterIn(BaseModel):
    email: str = Field(max_length=255)
    name: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=8, max_length=100)

    @field_validator("email")
    @classmethod
    def valid_email(cls, v: str) -> str:
        v = v.strip().lower()
        if not EMAIL_RE.match(v):
            raise ValueError("Invalid email address")
        return v

    @field_validator("name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Name cannot be empty")
        return v


class LoginIn(BaseModel):
    email: str
    password: str


class AskIn(BaseModel):
    suspect_id: int = Field(gt=0)
    question: str = Field(min_length=3, max_length=300)

    @field_validator("question")
    @classmethod
    def strip_question(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 3:
            raise ValueError("Question is too short")
        return v


class InvestigateIn(BaseModel):
    location: str = Field(min_length=1, max_length=100)


class AccuseIn(BaseModel):
    suspect_id: int = Field(gt=0)


class SimulateIn(BaseModel):
    enabled: bool
