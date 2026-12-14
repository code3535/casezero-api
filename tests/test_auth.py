from tests.conftest import register


def test_register_and_login(client):
    register(client, "bob@test.com", "password123", "Bob")
    r = client.post("/api/auth/login", json={"email": "bob@test.com", "password": "password123"})
    assert r.status_code == 200
    assert r.json()["user"]["role"] == "player"


def test_register_rejects_bad_input(client):
    bad_email = client.post("/api/auth/register", json={"email": "nope", "password": "password123", "name": "X"})
    short_pw = client.post("/api/auth/register", json={"email": "x@test.com", "password": "123", "name": "X"})
    assert bad_email.status_code == 422
    assert short_pw.status_code == 422


def test_duplicate_email_rejected(client):
    register(client, "dup@test.com")
    r = client.post("/api/auth/register", json={"email": "dup@test.com", "password": "password123", "name": "Y"})
    assert r.status_code == 409


def test_wrong_password_rejected(client):
    register(client, "c@test.com", "password123")
    r = client.post("/api/auth/login", json={"email": "c@test.com", "password": "wrongpassword"})
    assert r.status_code == 401


def test_game_routes_require_login(client):
    for path in ["/api/case", "/api/suspects", "/api/clues/discovered"]:
        assert client.get(path).status_code == 401
    assert client.post("/api/ask", json={"suspect_id": 1, "question": "Where were you?"}).status_code == 401
    assert client.post("/api/accuse", json={"suspect_id": 1}).status_code == 401


def test_player_cannot_use_admin_routes(client, player):
    assert client.get("/api/admin/metrics", headers=player).status_code == 403
    assert client.post("/api/admin/test-alert", headers=player).status_code == 403


def test_admin_can_read_metrics(client, admin):
    r = client.get("/api/admin/metrics", headers=admin)
    assert r.status_code == 200
    categories = {m["category"] for m in r.json()["metrics"]}
    assert categories == {"system", "ai", "business"}
