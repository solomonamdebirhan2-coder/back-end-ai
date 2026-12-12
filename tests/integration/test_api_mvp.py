import asyncio
from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient

from solomon_chat.ai.provider import StreamEvent
from solomon_chat.api.v1 import messages as messages_api
from solomon_chat.config.settings import Settings
from solomon_chat.data.database import SessionLocal
from solomon_chat.data.models import UsageRecord, UserRecord
from solomon_chat.main import app


def register(client: TestClient) -> tuple[str, dict[str, str]]:
    email = f"{uuid4().hex}@example.com"
    response = client.post(
        "/v1/auth/register",
        json={"email": email, "password": "safe-password-123"},
    )
    assert response.status_code == 201
    token = response.json()["access_token"]
    return email, {"Authorization": f"Bearer {token}"}


def test_registration_conversation_and_chat_flow():
    with TestClient(app) as client:
        _email, headers = register(client)
        created = client.post(
            "/v1/conversations",
            json={"title": "My first chat"},
            headers=headers,
        )
        assert created.status_code == 201
        conversation_id = created.json()["id"]

        sent = client.post(
            f"/v1/conversations/{conversation_id}/messages",
            json={"content": "Hello Solomon Chat"},
            headers=headers,
        )
        assert sent.status_code == 200
        body = sent.json()
        assert body["user_message"]["content"] == "Hello Solomon Chat"
        assert body["assistant_message"]["role"] == "assistant"
        assert "demo mode" in body["assistant_message"]["content"]

        history = client.get(
            f"/v1/conversations/{conversation_id}/messages",
            headers=headers,
        )
        assert history.status_code == 200
        assert [item["role"] for item in history.json()] == ["user", "assistant"]


def test_streaming_chat_returns_server_sent_events():
    with TestClient(app) as client:
        _email, headers = register(client)
        conversation = client.post(
            "/v1/conversations", json={"title": "Streaming"}, headers=headers
        ).json()
        response = client.post(
            f"/v1/conversations/{conversation['id']}/messages/stream",
            json={"content": "Test streaming"},
            headers=headers,
        )
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        assert '"delta"' in response.text
        assert '"done": true' in response.text


def test_conversation_endpoints_require_authentication():
    with TestClient(app) as client:
        response = client.get("/v1/conversations")
        assert response.status_code == 401


def test_duplicate_registration_is_rejected_and_login_works():
    with TestClient(app) as client:
        email, _headers = register(client)
        duplicate = client.post(
            "/v1/auth/register",
            json={"email": email, "password": "safe-password-123"},
        )
        assert duplicate.status_code == 409

        login = client.post(
            "/v1/auth/login",
            json={"email": email, "password": "safe-password-123"},
        )
        assert login.status_code == 200
        assert login.json()["user"]["email"] == email

        bad_login = client.post(
            "/v1/auth/login",
            json={"email": email, "password": "wrong-password"},
        )
        assert bad_login.status_code == 401


def test_user_cannot_read_another_users_conversation():
    with TestClient(app) as client:
        _email1, first_headers = register(client)
        _email2, second_headers = register(client)
        conversation = client.post(
            "/v1/conversations", json={"title": "Private"}, headers=first_headers
        )
        response = client.get(
            f"/v1/conversations/{conversation.json()['id']}",
            headers=second_headers,
        )
        assert response.status_code == 404


def test_whitespace_only_message_is_rejected():
    with TestClient(app) as client:
        _email, headers = register(client)
        conversation = client.post(
            "/v1/conversations", json={"title": "Validation"}, headers=headers
        ).json()
        response = client.post(
            f"/v1/conversations/{conversation['id']}/messages",
            json={"content": "   "},
            headers=headers,
        )
        assert response.status_code == 422


def test_whitespace_only_conversation_title_is_rejected():
    with TestClient(app) as client:
        _email, headers = register(client)
        response = client.post(
            "/v1/conversations", json={"title": "   "}, headers=headers
        )
        assert response.status_code == 422


def test_rate_limit_counts_failed_provider_attempts():
    with TestClient(app) as client:
        email, headers = register(client)
        conversation = client.post(
            "/v1/conversations", json={"title": "Rate limit"}, headers=headers
        ).json()

        with SessionLocal() as db:
            user = db.query(UserRecord).filter_by(email=email).one()
            db.add_all([
                UsageRecord(
                    id=str(uuid4()),
                    user_id=user.id,
                    provider="mock",
                    model="mock",
                    input_chars=10,
                    output_chars=0,
                    status="failed",
                )
                for _ in range(10)
            ])
            db.commit()

        response = client.post(
            f"/v1/conversations/{conversation['id']}/messages",
            json={"content": "This request should be rate limited"},
            headers=headers,
        )
        assert response.status_code == 429
        assert "Request limit reached" in response.json()["detail"]


def test_usage_summary_reports_the_authenticated_users_activity():
    with TestClient(app) as client:
        _email, headers = register(client)
        conversation = client.post(
            "/v1/conversations", json={"title": "Usage summary"}, headers=headers
        ).json()
        sent = client.post(
            f"/v1/conversations/{conversation['id']}/messages",
            json={"content": "Count this usage"},
            headers=headers,
        )
        assert sent.status_code == 200

        usage = client.get("/v1/usage", headers=headers)
        assert usage.status_code == 200
        body = usage.json()
        assert body["requests_last_24_hours"] == 1
        assert body["daily_requests_remaining"] == 199
        assert body["input_chars_last_24_hours"] > 0
        assert body["input_tokens_reported_last_24_hours"] == 0
        assert body["output_tokens_reported_last_24_hours"] == 0
        assert body["successful_requests_without_token_usage_last_24_hours"] == 1
        assert body["estimated_cost_usd_reported_last_24_hours"] == "0"
        assert body["successful_requests_without_cost_estimate_last_24_hours"] == 1


def test_usage_summary_requires_authentication():
    with TestClient(app) as client:
        response = client.get("/v1/usage")
        assert response.status_code == 401


def test_chat_endpoint_returns_gateway_timeout_for_slow_provider(monkeypatch):
    class SlowProvider:
        name = "slow-test"
        model = "slow-model"

        async def generate(self, messages):
            await asyncio.sleep(1.2)
            return "too late"

        async def stream(self, messages):
            await asyncio.sleep(1.2)
            yield StreamEvent(text="too late")

    monkeypatch.setattr(messages_api, "get_ai_provider", lambda: SlowProvider())
    monkeypatch.setattr(
        messages_api, "get_settings",
        lambda: Settings(provider_timeout_seconds=1),
    )

    with TestClient(app) as client:
        _email, headers = register(client)
        conversation = client.post(
            "/v1/conversations",
            json={"title": "Provider timeout"},
            headers=headers,
        ).json()
        response = client.post(
            f"/v1/conversations/{conversation['id']}/messages",
            json={"content": "This provider will be slow"},
            headers=headers,
        )

    assert response.status_code == 504
    assert response.json()["detail"] == "AI provider timed out. Please try again."


def test_chat_endpoint_hides_provider_exception_details_and_logs_safe_metadata(monkeypatch, caplog):
    class ProviderFailure(RuntimeError):
        status_code = 503
        code = "UNAVAILABLE"

    class BrokenProvider:
        name = "broken-test"
        model = "broken-model"

        async def generate(self, messages):
            raise ProviderFailure("private provider diagnostic")

        async def stream(self, messages):
            raise ProviderFailure("private provider diagnostic")
            yield ""

    monkeypatch.setattr(messages_api, "get_ai_provider", lambda: BrokenProvider())

    with TestClient(app) as client:
        _email, headers = register(client)
        conversation = client.post(
            "/v1/conversations",
            json={"title": "Provider error"},
            headers=headers,
        ).json()
        response = client.post(
            f"/v1/conversations/{conversation['id']}/messages",
            json={"content": "Trigger a provider error"},
            headers=headers,
        )

    assert response.status_code == 502
    assert response.json()["detail"] == "AI provider request failed"
    assert "private provider diagnostic" not in response.text
    assert "status_code=503" in caplog.text
    assert "provider_code=UNAVAILABLE" in caplog.text
    assert "private provider diagnostic" not in caplog.text



def test_usage_summary_includes_provider_reported_token_counts():
    with TestClient(app) as client:
        email, headers = register(client)
        with SessionLocal() as db:
            user = db.query(UserRecord).filter_by(email=email).one()
            db.add(
                UsageRecord(
                    id=str(uuid4()),
                    user_id=user.id,
                    provider="openai",
                    model="test-model",
                    input_chars=100,
                    output_chars=80,
                    input_tokens=123,
                    output_tokens=45,
                    cost_usd=Decimal("0.00123"),
                    status="success",
                )
            )
            db.commit()

        usage = client.get("/v1/usage", headers=headers)
        assert usage.status_code == 200
        body = usage.json()
        assert body["input_tokens_reported_last_24_hours"] == 123
        assert body["output_tokens_reported_last_24_hours"] == 45
        assert body["successful_requests_without_token_usage_last_24_hours"] == 0
        assert body["estimated_cost_usd_reported_last_24_hours"] == "0.00123"
        assert body["successful_requests_without_cost_estimate_last_24_hours"] == 0


def test_streaming_usage_saves_provider_reported_token_counts(monkeypatch):
    class TokenStreamProvider:
        name = "token-stream-test"
        model = "stream-model"

        async def generate(self, messages):
            raise NotImplementedError

        async def stream(self, messages):
            yield StreamEvent(text="streamed reply")
            yield StreamEvent(input_tokens=50, output_tokens=4)

    monkeypatch.setattr(
        messages_api, "get_ai_provider", lambda: TokenStreamProvider()
    )
    monkeypatch.setattr(
        messages_api, "get_settings",
        lambda: Settings(
            input_cost_per_million_usd=Decimal("2"),
            output_cost_per_million_usd=Decimal("8"),
        ),
    )

    with TestClient(app) as client:
        email, headers = register(client)
        conversation = client.post(
            "/v1/conversations",
            json={"title": "Streaming token usage"},
            headers=headers,
        ).json()
        response = client.post(
            f"/v1/conversations/{conversation['id']}/messages/stream",
            json={"content": "Count streamed tokens"},
            headers=headers,
        )
        assert response.status_code == 200
        assert "streamed reply" in response.text

        usage = client.get("/v1/usage", headers=headers)
        body = usage.json()
        assert body["input_tokens_reported_last_24_hours"] == 50
        assert body["output_tokens_reported_last_24_hours"] == 4
        assert body["successful_requests_without_token_usage_last_24_hours"] == 0
        assert body["estimated_cost_usd_reported_last_24_hours"] == "0.000132"
        assert body["successful_requests_without_cost_estimate_last_24_hours"] == 0


def test_daily_estimated_cost_limit_blocks_requests_at_budget(monkeypatch):
    with TestClient(app) as client:
        email, headers = register(client)
        conversation = client.post(
            "/v1/conversations",
            json={"title": "Daily cost limit"},
            headers=headers,
        ).json()

        with SessionLocal() as db:
            user = db.query(UserRecord).filter_by(email=email).one()
            db.add(
                UsageRecord(
                    id=str(uuid4()),
                    user_id=user.id,
                    provider="openai",
                    model="test-model",
                    input_chars=10,
                    output_chars=10,
                    input_tokens=100,
                    output_tokens=100,
                    cost_usd=Decimal("1.25"),
                    status="success",
                )
            )
            db.commit()

        monkeypatch.setattr(
            messages_api,
            "get_settings",
            lambda: Settings(
                input_cost_per_million_usd=Decimal("2"),
                output_cost_per_million_usd=Decimal("8"),
                max_daily_estimated_cost_usd=Decimal("1"),
            ),
        )
        response = client.post(
            f"/v1/conversations/{conversation['id']}/messages",
            json={"content": "This should be blocked by the daily budget"},
            headers=headers,
        )

    assert response.status_code == 429
    assert response.json()["detail"] == "Daily estimated cost limit reached."


def test_login_is_throttled_after_configured_failed_attempts(monkeypatch):
    from solomon_chat.api.v1 import auth as auth_api

    monkeypatch.setattr(
        auth_api,
        "get_settings",
        lambda: Settings(
            max_login_attempts_per_email=2,
            max_login_attempts_per_ip=50,
        ),
    )

    with TestClient(app, client=("192.0.2.40", 54320)) as client:
        email, _headers = register(client)
        for _ in range(2):
            failed = client.post(
                "/v1/auth/login",
                json={"email": email, "password": "incorrect-password"},
            )
            assert failed.status_code == 401

        blocked = client.post(
            "/v1/auth/login",
            json={"email": email, "password": "incorrect-password"},
        )

    assert blocked.status_code == 429
    assert blocked.headers["retry-after"] == "900"
    assert blocked.json()["detail"] == "Too many login attempts. Try again later."


def test_successful_login_clears_email_failure_count(monkeypatch):
    from solomon_chat.api.v1 import auth as auth_api

    monkeypatch.setattr(
        auth_api,
        "get_settings",
        lambda: Settings(
            max_login_attempts_per_email=2,
            max_login_attempts_per_ip=50,
        ),
    )

    with TestClient(app, client=("192.0.2.41", 54321)) as client:
        email, _headers = register(client)
        client.post(
            "/v1/auth/login",
            json={"email": email, "password": "incorrect-password"},
        )

        successful = client.post(
            "/v1/auth/login",
            json={"email": email, "password": "safe-password-123"},
        )
        next_failure = client.post(
            "/v1/auth/login",
            json={"email": email, "password": "incorrect-password"},
        )

    assert successful.status_code == 200
    assert next_failure.status_code == 401



def test_streaming_endpoint_reports_timeout_and_records_failed_usage(monkeypatch):
    class SlowStreamProvider:
        name = "slow-stream-test"
        model = "slow-stream-model"

        async def generate(self, messages):
            raise NotImplementedError

        async def stream(self, messages):
            yield StreamEvent(text="partial response")
            await asyncio.sleep(1.2)
            yield StreamEvent(text="too late")

    monkeypatch.setattr(
        messages_api, "get_ai_provider", lambda: SlowStreamProvider()
    )
    monkeypatch.setattr(
        messages_api, "get_settings",
        lambda: Settings(provider_timeout_seconds=1),
    )

    with TestClient(app) as client:
        email, headers = register(client)
        conversation = client.post(
            "/v1/conversations",
            json={"title": "Streaming provider timeout"},
            headers=headers,
        ).json()
        response = client.post(
            f"/v1/conversations/{conversation['id']}/messages/stream",
            json={"content": "This stream will time out"},
            headers=headers,
        )

        assert response.status_code == 200
        assert "partial response" in response.text
        assert "AI provider timed out. Please try again." in response.text
        assert "too late" not in response.text

        with SessionLocal() as db:
            user = db.query(UserRecord).filter_by(email=email).one()
            failed_attempt = (
                db.query(UsageRecord)
                .filter_by(user_id=user.id, provider="slow-stream-test")
                .one()
            )
            assert failed_attempt.status == "failed"
            assert failed_attempt.error_code == "ProviderTimeout"


def test_stream_failure_after_partial_output_does_not_save_incomplete_answer(
    monkeypatch,
):
    class InterruptedProvider:
        name = "interrupted-stream-test"
        model = "interrupted-model"

        async def generate(self, messages):
            raise NotImplementedError

        async def stream(self, messages):
            yield StreamEvent(text="partial answer")
            raise RuntimeError("private stream diagnostic")

    monkeypatch.setattr(
        messages_api, "get_ai_provider", lambda: InterruptedProvider()
    )

    with TestClient(app) as client:
        email, headers = register(client)
        conversation = client.post(
            "/v1/conversations",
            json={"title": "Interrupted stream"},
            headers=headers,
        ).json()
        response = client.post(
            f"/v1/conversations/{conversation['id']}/messages/stream",
            json={"content": "Test interrupted streaming"},
            headers=headers,
        )

        assert response.status_code == 200
        assert "partial answer" in response.text
        assert "AI response interrupted" in response.text
        assert "private stream diagnostic" not in response.text

        history = client.get(
            f"/v1/conversations/{conversation['id']}/messages",
            headers=headers,
        )
        assert history.status_code == 200
        assert [message["role"] for message in history.json()] == ["user"]

        with SessionLocal() as db:
            user = db.query(UserRecord).filter_by(email=email).one()
            failed_attempt = (
                db.query(UsageRecord)
                .filter_by(user_id=user.id, provider="interrupted-stream-test")
                .one()
            )
            assert failed_attempt.status == "failed"
            assert failed_attempt.error_code == "RuntimeError"


def test_login_throttle_separates_users_behind_a_trusted_proxy(monkeypatch):
    """Two different real IPs arriving through one proxy must not share a throttle bucket."""
    from solomon_chat.api.v1 import auth as auth_api

    secret = "p" * 40
    monkeypatch.setattr(
        auth_api,
        "get_settings",
        lambda: Settings(
            max_login_attempts_per_email=50,
            max_login_attempts_per_ip=2,
            trusted_proxy_secret=secret,
        ),
    )

    def proxied(ip: str) -> dict[str, str]:
        return {"x-proxy-secret": secret, "x-client-ip": ip}

    with TestClient(app, client=("192.0.2.50", 54330)) as client:
        email, _headers = register(client)
        for _ in range(2):
            failed = client.post(
                "/v1/auth/login",
                json={"email": email, "password": "incorrect-password"},
                headers=proxied("198.51.100.10"),
            )
            assert failed.status_code == 401

        same_user_blocked = client.post(
            "/v1/auth/login",
            json={"email": email, "password": "incorrect-password"},
            headers=proxied("198.51.100.10"),
        )
        other_user_allowed = client.post(
            "/v1/auth/login",
            json={"email": email, "password": "safe-password-123"},
            headers=proxied("198.51.100.11"),
        )

    assert same_user_blocked.status_code == 429
    assert other_user_allowed.status_code == 200
