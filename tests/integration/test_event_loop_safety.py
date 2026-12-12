"""Chat routes are ``async def``, so blocking database work must not run on the event loop.

A synchronous SQLAlchemy call made directly inside an ``async def`` route freezes
every other request until it returns. These tests spy on the database layer and
assert that each call happens in a worker thread (where no event loop is running).
"""

import asyncio
from uuid import uuid4

from fastapi.testclient import TestClient

from solomon_chat.api.v1 import messages as messages_api
from solomon_chat.data.repositories.messages import MessageRepository
from solomon_chat.data.repositories.usage import UsageRepository
from solomon_chat.main import app


def _event_loop_is_running() -> bool:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return False
    return True


def _spy(monkeypatch, owner, name: str, calls: list[tuple[str, bool]]) -> None:
    original = getattr(owner, name)

    def wrapper(*args, **kwargs):
        calls.append((name, _event_loop_is_running()))
        return original(*args, **kwargs)

    monkeypatch.setattr(owner, name, wrapper)


def _register(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/v1/auth/register",
        json={"email": f"{uuid4().hex}@example.com", "password": "safe-password-123"},
    )
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _spy_on_database_layer(monkeypatch) -> list[tuple[str, bool]]:
    calls: list[tuple[str, bool]] = []
    _spy(monkeypatch, messages_api, "enforce_usage_limits", calls)
    _spy(monkeypatch, UsageRepository, "add", calls)
    _spy(monkeypatch, UsageRepository, "finish", calls)
    _spy(monkeypatch, MessageRepository, "add_one", calls)
    _spy(monkeypatch, MessageRepository, "add_pair", calls)
    return calls


def test_send_message_runs_database_work_off_the_event_loop(monkeypatch):
    calls = _spy_on_database_layer(monkeypatch)
    with TestClient(app) as client:
        headers = _register(client)
        conversation = client.post(
            "/v1/conversations", json={"title": "Loop safety"}, headers=headers
        ).json()
        response = client.post(
            f"/v1/conversations/{conversation['id']}/messages",
            json={"content": "Hello"},
            headers=headers,
        )

    assert response.status_code == 200
    names = [name for name, _ in calls]
    assert {"enforce_usage_limits", "add", "add_pair", "finish"} <= set(names)
    assert all(not on_loop for _, on_loop in calls), calls


def test_stream_message_runs_database_work_off_the_event_loop(monkeypatch):
    calls = _spy_on_database_layer(monkeypatch)
    with TestClient(app) as client:
        headers = _register(client)
        conversation = client.post(
            "/v1/conversations", json={"title": "Loop safety stream"}, headers=headers
        ).json()
        response = client.post(
            f"/v1/conversations/{conversation['id']}/messages/stream",
            json={"content": "Hello"},
            headers=headers,
        )
        history = client.get(
            f"/v1/conversations/{conversation['id']}/messages", headers=headers
        )

    assert response.status_code == 200
    assert '"done": true' in response.text
    assert [item["role"] for item in history.json()] == ["user", "assistant"]
    names = [name for name, _ in calls]
    assert {"enforce_usage_limits", "add", "add_one", "finish"} <= set(names)
    assert all(not on_loop for _, on_loop in calls), calls
