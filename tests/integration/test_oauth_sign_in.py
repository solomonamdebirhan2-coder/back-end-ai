from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from solomon_chat.api.v1.auth import _sign_in_and_issue_code
from solomon_chat.data.database import SessionLocal
from solomon_chat.main import app


def _email() -> str:
    return f"{uuid4().hex}@example.com"


def test_new_identity_creates_an_account_and_a_one_time_login_code():
    email, subject = _email(), uuid4().hex
    with TestClient(app) as client:
        with SessionLocal() as db:
            code = _sign_in_and_issue_code(db, "google", subject, email)

        exchanged = client.post("/v1/auth/oauth/exchange", json={"code": code})
        assert exchanged.status_code == 200
        assert exchanged.json()["user"]["email"] == email
        assert exchanged.json()["access_token"]

        replay = client.post("/v1/auth/oauth/exchange", json={"code": code})
        assert replay.status_code == 401


def test_returning_identity_signs_in_to_the_same_account():
    email, subject = _email(), uuid4().hex
    with TestClient(app) as client:
        with SessionLocal() as db:
            first = _sign_in_and_issue_code(db, "microsoft", subject, email)
            second = _sign_in_and_issue_code(db, "microsoft", subject, email)

        first_user = client.post("/v1/auth/oauth/exchange", json={"code": first}).json()["user"]
        second_user = client.post("/v1/auth/oauth/exchange", json={"code": second}).json()["user"]
        assert first_user["id"] == second_user["id"]


def test_existing_password_account_is_never_linked_automatically():
    with TestClient(app) as client:
        email = _email()
        registered = client.post(
            "/v1/auth/register", json={"email": email, "password": "safe-password-123"}
        )
        assert registered.status_code == 201

        with SessionLocal() as db, pytest.raises(HTTPException) as error:
            _sign_in_and_issue_code(db, "google", uuid4().hex, email)

    assert error.value.status_code == 409
    assert "automatic account linking is disabled" in error.value.detail


@pytest.mark.parametrize("payload", [{}, {"code": ""}, {"code": "too-short"}, {"code": "x" * 201}])
def test_exchange_rejects_missing_or_malformed_codes_with_400(payload):
    with TestClient(app) as client:
        response = client.post("/v1/auth/oauth/exchange", json=payload)
    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid sign-in code."


def test_exchange_rejects_an_unknown_but_well_formed_code():
    with TestClient(app) as client:
        response = client.post("/v1/auth/oauth/exchange", json={"code": "u" * 43})
    assert response.status_code == 401
