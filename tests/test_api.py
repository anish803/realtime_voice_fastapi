import os
from datetime import datetime, timedelta, timezone

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-that-is-long-enough")
os.environ.setdefault("OPENAI_API_KEY", "sk-test-key")
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_realtime_voice.db")

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app
from app.config import get_settings
from app.services.openai_realtime import session_config


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    return TestClient(app)


def register_and_login(client: TestClient) -> str:
    response = client.post("/api/auth/register", json={"username": "demo", "password": "demo-pass-123"})
    assert response.status_code == 201, response.text
    response = client.post(
        "/api/auth/token",
        data={"username": "demo", "password": "demo-pass-123"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_realtime_session_instructions_enforce_language():
    config = session_config(
        settings=get_settings(),
        model="gpt-realtime",
        voice="marin",
        language="en",
        instructions="You are concise.",
    )

    assert "Use English for all spoken and written responses" in config["instructions"]
    assert config["audio"]["input"]["transcription"]["language"] == "en"


def test_auth_flow(client):
    token = register_and_login(client)
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["username"] == "demo"


@pytest.mark.asyncio
async def test_create_session_and_save_transcript(client, monkeypatch):
    async def fake_create_client_secret(**kwargs):
        expires_at = datetime.now(timezone.utc) + timedelta(seconds=60)
        return {
            "raw": {},
            "client_secret": {"value": "ek_test_fake", "expires_at": int(expires_at.timestamp())},
            "client_secret_expires_at": expires_at,
            "openai_session_id": "sess_test_123",
        }

    monkeypatch.setattr("app.routers.realtime.create_client_secret", fake_create_client_secret)

    token = register_and_login(client)
    auth = {"Authorization": f"Bearer {token}"}
    response = client.post("/api/realtime/sessions", headers=auth, json={"language": "en"})
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["client_secret"]["value"] == "ek_test_fake"
    session_id = body["session_id"]

    response = client.post(
        f"/api/realtime/sessions/{session_id}/transcripts",
        headers=auth,
        json={
            "role": "user",
            "text": "Hello assistant",
            "event_type": "conversation.item.input_audio_transcription.completed",
            "item_id": "item_1",
            "is_final": True,
        },
    )
    assert response.status_code == 201, response.text

    response = client.get(f"/api/realtime/sessions/{session_id}/transcripts", headers=auth)
    assert response.status_code == 200
    assert response.json()[0]["text"] == "Hello assistant"

    response = client.post(
        f"/api/realtime/sessions/{session_id}/interruptions",
        headers=auth,
        json={"reason": "manual_button"},
    )
    assert response.status_code == 201, response.text

    response = client.post(f"/api/realtime/sessions/{session_id}/end", headers=auth)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "ended"
