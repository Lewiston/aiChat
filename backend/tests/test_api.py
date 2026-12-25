"""API tests: run with `pytest` from the backend folder. Uses a throwaway SQLite file and a fake Gemini."""

import importlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("FRONTEND_ORIGIN", "https://chat.example")
    for name in ("app", "rate_limit", "config"):
        sys.modules.pop(name, None)
    app_module = importlib.import_module("app")
    # Never call the real Gemini from tests.
    monkeypatch.setattr(app_module, "client_response", lambda text: f"echo: {text}")
    return app_module.app.test_client()


def send(client, text, ip="1.1.1.1"):
    return client.post("/api/messages", json={"message": text}, headers={"X-Real-IP": ip})


def test_send_saves_message_and_bot_reply(client):
    response = send(client, "Hello")
    assert response.status_code == 201
    assert response.get_json()["bot"]["message"] == "echo: Hello"
    messages = client.get("/api/messages").get_json()
    assert [(m["sender"], m["message"]) for m in messages] == [("user", "Hello"), ("bot", "echo: Hello")]


def test_empty_and_too_long_messages_are_rejected(client):
    assert send(client, "   ").status_code == 400
    assert send(client, "x" * 2001).status_code == 400
    assert client.get("/api/messages").get_json() == []


def test_clear_removes_everything(client):
    send(client, "Hi")
    assert client.delete("/api/messages", headers={"X-Real-IP": "1.1.1.1"}).status_code == 200
    assert client.get("/api/messages").get_json() == []


def test_eleventh_write_of_the_day_is_limited_per_visitor(client):
    for i in range(10):
        assert send(client, f"m{i}").status_code == 201
    limited = send(client, "one too many")
    assert limited.status_code == 429
    assert "10 a day" in limited.get_json()["error"]
    assert int(limited.headers["Retry-After"]) > 0
    # Clearing counts as a write too.
    assert client.delete("/api/messages", headers={"X-Real-IP": "1.1.1.1"}).status_code == 429
    # Another visitor still gets through, and reading is never limited.
    assert send(client, "hello", ip="2.2.2.2").status_code == 201
    assert client.get("/api/messages", headers={"X-Real-IP": "1.1.1.1"}).status_code == 200


def test_site_wide_chat_cap(client, monkeypatch):
    sys.modules["app"].CHAT_GLOBAL_PER_DAY = 3
    for i in range(3):
        assert send(client, f"m{i}", ip=f"10.0.0.{i}").status_code == 201
    capped = send(client, "fourth", ip="10.0.0.99")
    assert capped.status_code == 429
    assert "resting" in capped.get_json()["error"]


def test_cors_only_allows_the_frontend(client):
    allowed = client.get("/api/messages", headers={"Origin": "https://chat.example"})
    assert allowed.headers.get("Access-Control-Allow-Origin") == "https://chat.example"
    other = client.get("/api/messages", headers={"Origin": "https://evil.example"})
    assert "Access-Control-Allow-Origin" not in other.headers


def test_missing_database_url_fails_clearly(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DB_URI", raising=False)
    sys.modules.pop("config", None)
    config = importlib.import_module("config")
    with pytest.raises(RuntimeError, match="DATABASE_URL or DB_URI"):
        config.database_url("DATABASE_URL", "DB_URI")
    monkeypatch.setenv("DATABASE_URL", "postgres://u:p@h/db")
    assert config.database_url("DATABASE_URL").startswith("postgresql://")
