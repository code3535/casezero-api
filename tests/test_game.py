from tests.conftest import register


def test_suspects_do_not_expose_secrets(client, player):
    suspects = client.get("/api/suspects", headers=player).json()
    assert len(suspects) == 4
    for s in suspects:
        assert "is_culprit" not in s and "knowledge" not in s and "persona" not in s


def test_progress_is_per_player(client):
    alice = register(client, "alice@test.com")
    bob = register(client, "bob@test.com")
    r = client.post("/api/investigate", headers=alice, json={"location": "Security room"})
    assert r.json()["clue"]["title"] == "Security Footage"
    assert len(client.get("/api/clues/discovered", headers=alice).json()) == 1
    assert client.get("/api/clues/discovered", headers=bob).json() == []


def test_same_clue_not_found_twice(client, player):
    client.post("/api/investigate", headers=player, json={"location": "Security room"})
    again = client.post("/api/investigate", headers=player, json={"location": "Security room"})
    assert again.json()["clue"] is None


def test_unknown_location_is_404(client, player):
    r = client.post("/api/investigate", headers=player, json={"location": "Moon"})
    assert r.status_code == 404


def test_correct_accusation_reveals_solution_and_scores(client, player):
    suspects = client.get("/api/suspects", headers=player).json()
    guard = next(s for s in suspects if s["name"] == "James Wilson")
    r = client.post("/api/accuse", headers=player, json={"suspect_id": guard["id"]})
    body = r.json()
    assert body["correct"] is True and body["score"] == 100 and "motive" in body
    assert client.get("/api/history", headers=player).json()[0]["correct"] is True


def test_wrong_accusation_hides_solution(client, player):
    r = client.post("/api/accuse", headers=player, json={"suspect_id": 1})
    body = r.json()
    assert body["correct"] is False
    assert "motive" not in body and "explanation" not in body


def test_ask_validates_input(client, player):
    assert client.post("/api/ask", headers=player, json={"suspect_id": 1, "question": "hi"}).status_code == 422
    r = client.post("/api/ask", headers=player, json={"suspect_id": 999, "question": "Where were you?"})
    assert r.status_code == 404
