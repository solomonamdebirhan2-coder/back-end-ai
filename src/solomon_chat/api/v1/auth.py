from datetime import datetime, timedelta, timezone
import hmac
from hashlib import sha256
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from solomon_chat.config.settings import get_settings
from solomon_chat.data.database import get_db
from solomon_chat.data.models import UserRecord
from solomon_chat.data.repositories.login_attempts import LoginAttemptRepository
from solomon_chat.data.repositories.users import UserRepository
from solomon_chat.infrastructure.security.passwords import hash_password, verify_password
from solomon_chat.infrastructure.security.tokens import create_access_token
from solomon_chat.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    users = UserRepository(db)
    if users.get_by_email(payload.email):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = UserRecord(
        id=str(uuid4()),
        email=payload.email,
        password_hash=hash_password(payload.password),
    )
    try:
        user = users.add(user)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account with this email already exists") from exc
    return TokenResponse(access_token=create_access_token(user.id), user=UserResponse.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    settings = get_settings()
    attempts = LoginAttemptRepository(db)
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(minutes=settings.login_rate_window_minutes)
    source_ip = request.client.host if request.client else "unknown"
    secret = settings.jwt_secret_key.encode("utf-8")
    email_fingerprint = hmac.new(
        secret, payload.email.strip().casefold().encode("utf-8"), sha256
    ).hexdigest()
    ip_fingerprint = hmac.new(
        secret, source_ip.encode("utf-8"), sha256
    ).hexdigest()

    attempts.cleanup_before(now - timedelta(days=1))
    if (
        attempts.count_email_failures_since(email_fingerprint, window_start)
        >= settings.max_login_attempts_per_email
        or attempts.count_ip_failures_since(ip_fingerprint, window_start)
        >= settings.max_login_attempts_per_ip
    ):
        raise HTTPException(
            status_code=429,
            detail="Too many login attempts. Try again later.",
            headers={"Retry-After": str(settings.login_rate_window_minutes * 60)},
        )

    user = UserRepository(db).get_by_email(payload.email)
    if user is None or not verify_password(payload.password, user.password_hash):
        attempts.record(email_fingerprint, ip_fingerprint, succeeded=False)
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    attempts.clear_email_failures(email_fingerprint)
    attempts.record(email_fingerprint, ip_fingerprint, succeeded=True)
    return TokenResponse(
        access_token=create_access_token(user.id),
        user=UserResponse.model_validate(user),
    )
