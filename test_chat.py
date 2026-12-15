import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models import User, ChatSession, Message


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def get_headers(client):
    client.post("/auth/register", json={"username": "tester", "password": "secret123"})
    result = client.post("/auth/login", json={"username": "tester", "password": "secret123"})
    return {"Authorization": "Bearer " + result.json()["access_token"]}


def test_create_session(client):
    headers = get_headers(client)
    response = client.post("/chat/session", headers=headers)
    assert response.status_code == 200
    assert "session_id" in response.json()


def test_message_and_history(client):
    headers = get_headers(client)
    session_id = client.post("/chat/session", headers=headers).json()["session_id"]

    response = client.post(
        "/chat/message",
        headers=headers,
        json={"session_id": session_id, "text": "Привет"},
    )
    assert response.status_code == 200

    history = client.get(f"/chat/history/{session_id}", headers=headers)
    assert len(history.json()) == 2
    assert history.json()[0]["sender"] == "user"
    assert history.json()[1]["sender"] == "bot"


def test_empty_message(client):
    headers = get_headers(client)
    session_id = client.post("/chat/session", headers=headers).json()["session_id"]

    response = client.post(
        "/chat/message",
        headers=headers,
        json={"session_id": session_id, "text": "   "},
    )
    assert response.status_code == 422
