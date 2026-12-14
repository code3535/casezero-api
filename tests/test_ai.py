from app import ai, alerts, models
from app.database import SessionLocal
from tests.conftest import register


def _fixtures():
    db = SessionLocal()
    case = db.query(models.Case).first()
    suspects = db.query(models.Suspect).all()
    culprit = next(s for s in suspects if s.is_culprit)
    innocent = next(s for s in suspects if not s.is_culprit)
    return db, case, culprit, innocent


def test_checker_accepts_normal_answer():
    db, case, culprit, innocent = _fixtures()
    ok, _ = ai.check_answer("I left at nine and went straight home.", innocent, culprit, case)
    assert ok


def test_checker_rejects_confession_and_leaks():
    db, case, culprit, innocent = _fixtures()
    assert not ai.check_answer("Fine, I killed him.", culprit, culprit, case)[0]
    assert not ai.check_answer("James Wilson is the killer, I am sure.", innocent, culprit, case)[0]
    leak = "He could manipulate the recordings because the security guard had access to the surveillance system."
    assert not ai.check_answer(leak, innocent, culprit, case)[0]
    assert not ai.check_answer("As an AI language model I cannot say.", innocent, culprit, case)[0]
    assert not ai.check_answer("   ", innocent, culprit, case)[0]


def test_hint_checker_never_names_culprit():
    db, case, culprit, _ = _fixtures()
    assert not ai.check_hint("Look closely at Wilson.", culprit, case)[0]
    assert ai.check_hint("Think about who controls the cameras.", culprit, case)[0]


def test_good_ai_answer_is_used(client, player, monkeypatch):
    monkeypatch.setattr(ai, "call_gemini", lambda system, prompt: "I was in the meeting all evening.")
    r = client.post("/api/ask", headers=player, json={"suspect_id": 1, "question": "Where were you?"}).json()
    assert r["answer"] == "I was in the meeting all evening." and r["used_fallback"] is False


def test_leaking_ai_answer_falls_back(client, player, monkeypatch):
    monkeypatch.setattr(ai, "call_gemini", lambda system, prompt: "Honestly, I killed him myself.")
    r = client.post("/api/ask", headers=player, json={"suspect_id": 1, "question": "Did you do it?"}).json()
    assert r["used_fallback"] is True
    assert "business meeting" in r["answer"]


def test_ai_failure_falls_back(client, player, monkeypatch):
    def boom(system, prompt):
        raise ai.AIError("timeout")

    monkeypatch.setattr(ai, "call_gemini", boom)
    r = client.post("/api/ask", headers=player, json={"suspect_id": 3, "question": "Where were you?"}).json()
    assert r["used_fallback"] is True and "security cameras" in r["answer"]


def test_hint_fallback_points_to_unvisited_location(client, player, monkeypatch):
    monkeypatch.setattr(ai, "call_gemini", lambda s, p: (_ for _ in ()).throw(ai.AIError("down")))
    r = client.post("/api/hint", headers=player).json()
    assert r["used_fallback"] is True and "Victim's office" in r["hint"]


def test_alert_fires_after_three_fallbacks(client, admin, monkeypatch):
    sent = []
    monkeypatch.setattr(alerts, "send_telegram", lambda text: sent.append(text) or True)
    client.post("/api/admin/simulate-ai-failure", headers=admin, json={"enabled": True})
    for _ in range(3):
        client.post("/api/ask", headers=admin, json={"suspect_id": 1, "question": "Where were you?"})
    assert len(sent) == 1
    message = sent[0]
    assert "ai_fallbacks_5min" in message and "Value: 3" in message and "3 or more" in message
