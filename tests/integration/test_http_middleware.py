import re

from fastapi.testclient import TestClient

from solomon_chat.main import app


def test_request_id_is_returned_and_security_headers_are_set():
    with TestClient(app) as client:
        response = client.get("/health", headers={"X-Request-ID": "trace-123"})

    assert response.status_code == 200
    assert response.headers["x-request-id"] == "trace-123"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"


def test_invalid_request_id_is_replaced_with_generated_id():
    with TestClient(app) as client:
        response = client.get(
            "/health",
            headers={"X-Request-ID": "bad id\r\nInjected: yes"},
        )

    assert response.status_code == 200
    request_id = response.headers["x-request-id"]
    assert re.fullmatch(r"[0-9a-f-]{36}", request_id)


def test_request_id_is_returned_for_api_responses():
    with TestClient(app) as client:
        response = client.get("/health", headers={"X-Request-ID": "trace-api"})

    assert response.headers["x-request-id"] == "trace-api"
