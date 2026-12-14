"""AI service: Gemini suspect answers and hints, with output checks and safe fallbacks.

The API key is read from the environment and is only used here, on the backend.
"""
import logging
import os
import re
import time

import httpx
from sqlalchemy.orm import Session

from app import models

log = logging.getLogger("casezero.ai")

# Used by the admin "simulate AI failure" switch so the live alert can be demonstrated.
STATE = {"simulate_failure": False}

ACCUSATION_WORDS = ("killed", "murder", "guilty", "culprit", "did it", "the killer")


class AIError(Exception):
    pass


# ---------------------------------------------------------------- Gemini call
def call_gemini(system: str, prompt: str) -> str:
    if STATE["simulate_failure"]:
        raise AIError("simulated failure")
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise AIError("GEMINI_API_KEY is not set")
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.8,
            "maxOutputTokens": 1000,
        },
    }
    try:
        response = httpx.post(url, headers={"x-goog-api-key": key}, json=body, timeout=15)
    except httpx.HTTPError as exc:
        raise AIError(f"network error: {exc}")
    if response.status_code != 200:
        raise AIError(f"HTTP {response.status_code}: {response.text[:200]}")
    try:
        return response.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (KeyError, IndexError, ValueError):
        raise AIError("unexpected response format")


# ------------------------------------------------------------- output checks
def _words(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower())


def _leaks_secret(answer: str, case: models.Case) -> bool:
    """True if the answer repeats 5 or more consecutive words of the secret solution."""
    answer_text = " ".join(_words(answer))
    for secret in (case.solution_motive, case.solution_explanation):
        words = _words(secret)
        for i in range(len(words) - 4):
            if " ".join(words[i : i + 5]) in answer_text:
                return True
    return False


def check_answer(text, suspect: models.Suspect, culprit: models.Suspect, case: models.Case):
    """Rules every suspect answer must pass. Returns (ok, reason)."""
    if not text or not text.strip():
        return False, "empty answer"
    if len(text) > 700:
        return False, "answer too long"
    lowered = text.lower()
    if "as an ai" in lowered or "language model" in lowered:
        return False, "broke character"
    if re.search(r"\bi (killed|murdered|did it)\b|\bi am the (killer|murderer|culprit)\b", lowered):
        return False, "confession"
    if _leaks_secret(text, case):
        return False, "leaked the solution"
    if suspect.id != culprit.id:
        mentions_culprit = culprit.name.lower() in lowered
        if mentions_culprit and any(w in lowered for w in ACCUSATION_WORDS):
            return False, "named the culprit"
    return True, ""


def check_hint(text, culprit: models.Suspect, case: models.Case):
    if not text or not text.strip():
        return False, "empty hint"
    if len(text) > 500:
        return False, "hint too long"
    lowered = text.lower()
    last_name = culprit.name.split()[-1].lower()
    if culprit.name.lower() in lowered or last_name in lowered:
        return False, "named the culprit"
    if _leaks_secret(text, case):
        return False, "leaked the solution"
    return True, ""


# ----------------------------------------------------------------- pipeline
def run_ai(db: Session, user_id, kind: str, system: str, prompt: str, fallback: str, check):
    """Call the AI, check the output, fall back safely, and log the call.

    Returns (text, used_fallback, error).
    """
    start = time.perf_counter()
    text, error = None, None
    try:
        text = call_gemini(system, prompt)
        ok, reason = check(text)
        if not ok:
            error = f"rejected: {reason}"
            text = None
    except AIError as exc:
        error = str(exc)
        text = None
    except Exception as exc:  # never let an AI problem break the game
        log.exception("unexpected AI error")
        error = f"unexpected: {exc}"
        text = None

    used_fallback = text is None
    latency_ms = int((time.perf_counter() - start) * 1000)
    db.add(
        models.AICall(
            user_id=user_id,
            kind=kind,
            latency_ms=latency_ms,
            used_fallback=used_fallback,
            error=error,
        )
    )
    db.commit()
    return (fallback if used_fallback else text), used_fallback, error


def answer_question(db: Session, user_id, suspect, question: str, case, culprit):
    system = (
        f"You are {suspect.name}, the {suspect.occupation}, a suspect in a murder mystery game "
        f"called '{case.title}'. Stay in character at all times.\n"
        f"Personality: {suspect.persona}\n"
        f"Case background: {case.description}\n"
        f"What you know (and ONLY this): {suspect.knowledge}\n"
        "Rules: answer in 1 to 3 short sentences, in first person. Never say you are an AI. "
        "Never reveal who the killer is or why. Never confess to the murder. "
        "If you do not know something, say so in character."
    )
    return run_ai(
        db,
        user_id,
        "answer",
        system,
        f"The detective asks you: {question}",
        suspect.fallback_answer,
        lambda t: check_answer(t, suspect, culprit, case),
    )


def give_hint(db: Session, user_id, case, culprit, discovered_titles, next_location):
    system = (
        "You are a helpful assistant inside a detective game. Give the player ONE short hint "
        "(1 or 2 sentences) that nudges them toward their next step. Never name the killer "
        "and never state the motive."
    )
    prompt = (
        f"Case: {case.description}\n"
        f"Clues already found: {', '.join(discovered_titles) or 'none'}\n"
        f"Secret (do NOT reveal): the culprit is {culprit.name}; {case.solution_motive}\n"
        "Write the hint."
    )
    if next_location:
        fallback = f"You have not searched everywhere yet. Try investigating the {next_location}."
    else:
        fallback = "You have found every clue. Compare the suspects' alibis with the evidence."
    return run_ai(
        db, user_id, "hint", system, prompt, fallback, lambda t: check_hint(t, culprit, case)
    )
