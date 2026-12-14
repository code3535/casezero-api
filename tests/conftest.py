import os
import tempfile

# Use a throwaway database for tests. This must happen before the app is imported.
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.name}"
os.environ["JWT_SECRET"] = "test-secret"
os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("TELEGRAM_BOT_TOKEN", None)

import pytest
from fastapi.testclient import TestClient

from app import ai, alerts
from app.database import Base, SessionLocal, engine
from app.main import app
from app.seed import seed


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    ai.STATE["simulate_failure"] = False
    alerts.reset_cooldowns()
    yield


@pytest.fixture
def client():
    return TestClient(app)


def register(client, email="a@test.com", password="password123", name="Alice"):
    r = client.post("/api/auth/register", json={"email": email, "password": password, "name": name})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def player(client):
    return register(client)


@pytest.fixture
def admin(client):
    r = client.post("/api/auth/login", json={"email": "admin@casezero.com", "password": "Admin12345!"})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
