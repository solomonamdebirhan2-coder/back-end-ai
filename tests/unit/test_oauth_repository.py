from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from solomon_chat.data.database import Base
from solomon_chat.data.models import OAuthLoginCodeRecord, UserRecord, UserIdentityRecord
from solomon_chat.data.repositories.oauth import OAuthRepository


def make_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return Session(engine)


def test_oauth_login_code_is_single_use():
    db = make_db()
    user_id = str(uuid4())
    db.add(UserRecord(id=user_id, email="social@example.com", password_hash="not-used"))
    raw_code = "example-one-time-code-for-testing"
    repo = OAuthRepository(db)
    repo.add_login_code(OAuthLoginCodeRecord(
        code_hash=__import__("hashlib").sha256(raw_code.encode()).hexdigest(),
        user_id=user_id,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=2),
    ))
    now = datetime.now(timezone.utc)
    assert repo.consume_login_code(__import__("hashlib").sha256(raw_code.encode()).hexdigest(), now) == user_id
    assert repo.consume_login_code(__import__("hashlib").sha256(raw_code.encode()).hexdigest(), now) is None
    db.close()


def test_expired_oauth_login_code_is_rejected():
    db = make_db()
    user_id = str(uuid4())
    db.add(UserRecord(id=user_id, email="expired@example.com", password_hash="not-used"))
    raw_code = "expired-one-time-code-for-testing"
    code_hash = __import__("hashlib").sha256(raw_code.encode()).hexdigest()
    repo = OAuthRepository(db)
    repo.add_login_code(OAuthLoginCodeRecord(
        code_hash=code_hash,
        user_id=user_id,
        expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
    ))
    assert repo.consume_login_code(code_hash, datetime.now(timezone.utc)) is None
    db.close()


def test_provider_identity_lookup():
    db = make_db()
    user_id = str(uuid4())
    db.add(UserRecord(id=user_id, email="identity@example.com", password_hash="not-used"))
    db.add(UserIdentityRecord(
        id=str(uuid4()), user_id=user_id, provider="google", subject="google-subject-123"
    ))
    db.commit()
    assert OAuthRepository(db).get_identity("google", "google-subject-123").user_id == user_id
    assert OAuthRepository(db).get_identity("microsoft", "google-subject-123") is None
    db.close()
