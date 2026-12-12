from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
from hashlib import sha256
from urllib.parse import urlencode
from uuid import uuid4

from authlib.integrations.starlette_client import OAuth
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from solomon_chat.api.client_ip import get_client_ip
from solomon_chat.config.settings import get_settings
from solomon_chat.data.database import get_db
from solomon_chat.data.models import OAuthLoginCodeRecord, UserIdentityRecord, UserRecord
from solomon_chat.data.repositories.login_attempts import LoginAttemptRepository
from solomon_chat.data.repositories.oauth import OAuthRepository
from solomon_chat.data.repositories.users import UserRepository
from solomon_chat.infrastructure.security.passwords import hash_password, verify_password
from solomon_chat.infrastructure.security.tokens import create_access_token
from solomon_chat.schemas.auth import (
    LoginRequest,
    OAuthExchangeRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["authentication"])
oauth = OAuth()


def _oauth_client(provider: str):
    settings = get_settings()
    if provider == "google":
        if not settings.google_client_id or not settings.google_client_secret:
            raise HTTPException(status_code=503, detail="Google sign-in is not configured yet")
        oauth.register(
            name="google",
            client_id=settings.google_client_id,
            client_secret=settings.google_client_secret,
            server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
            client_kwargs={"scope": "openid email profile", "code_challenge_method": "S256"},
        )
    elif provider == "microsoft":
        if not settings.microsoft_client_id or not settings.microsoft_client_secret:
            raise HTTPException(status_code=503, detail="Microsoft sign-in is not configured yet")
        oauth.register(
            name="microsoft",
            client_id=settings.microsoft_client_id,
            client_secret=settings.microsoft_client_secret,
            server_metadata_url=(
                f"https://login.microsoftonline.com/{settings.microsoft_tenant}/v2.0/"
                ".well-known/openid-configuration"
            ),
            client_kwargs={"scope": "openid email profile", "code_challenge_method": "S256"},
        )
    return oauth.create_client(provider)


async def _start_oauth(provider: str, request: Request):
    client = _oauth_client(provider)
    settings = get_settings()
    nonce = secrets.token_urlsafe(32)
    request.session[f"{provider}_oauth_nonce"] = nonce
    callback = f"{settings.public_api_url.rstrip('/')}/v1/auth/{provider}/callback"
    return await client.authorize_redirect(request, callback, nonce=nonce)


@router.get("/google")
async def google_login(request: Request):
    try:
        return await _start_oauth("google", request)
    except HTTPException as exc:
        settings = get_settings()
        return RedirectResponse(
            f"{settings.frontend_url.rstrip('/')}/?{urlencode({'oauth_error': exc.detail})}",
            status_code=303,
        )


@router.get("/microsoft")
async def microsoft_login(request: Request):
    try:
        return await _start_oauth("microsoft", request)
    except HTTPException as exc:
        settings = get_settings()
        return RedirectResponse(
            f"{settings.frontend_url.rstrip('/')}/?{urlencode({'oauth_error': exc.detail})}",
            status_code=303,
        )


def _sign_in_and_issue_code(db: Session, provider: str, subject: str, email: str) -> str:
    """Find or create the user for an OAuth identity and issue a one-time login code.

    Synchronous on purpose: it runs database queries and Argon2 hashing, so the async
    callback runs it with ``run_in_threadpool`` instead of blocking the event loop.
    """
    repo = OAuthRepository(db)
    identity = repo.get_identity(provider, subject)
    if identity:
        user = UserRepository(db).get_by_id(identity.user_id)
    else:
        users = UserRepository(db)
        if users.get_by_email(email):
            raise HTTPException(
                status_code=409,
                detail="This email already has an account. Use that account’s existing sign-in method; automatic account linking is disabled for safety.",
            )
        user = UserRecord(
            id=str(uuid4()),
            email=email,
            password_hash=hash_password(secrets.token_urlsafe(48)),
        )
        try:
            db.add(user)
            db.flush()
            repo.add_identity(UserIdentityRecord(
                id=str(uuid4()), user_id=user.id, provider=provider, subject=subject
            ))
            db.commit()
            db.refresh(user)
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(status_code=409, detail="This account could not be linked. Please try again.") from exc

    if user is None:
        raise HTTPException(status_code=401, detail="The Solomon Chat account could not be found.")

    raw_code = secrets.token_urlsafe(32)
    repo.add_login_code(OAuthLoginCodeRecord(
        code_hash=hashlib.sha256(raw_code.encode()).hexdigest(),
        user_id=user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=2),
    ))
    return raw_code


async def _finish_oauth(provider: str, request: Request, db: Session):
    settings = get_settings()
    client = _oauth_client(provider)
    expected_nonce = request.session.pop(f"{provider}_oauth_nonce", None)
    if not expected_nonce:
        raise HTTPException(status_code=400, detail="OAuth session expired. Please try again.")
    token = await client.authorize_access_token(request)
    claims = token.get("userinfo")
    if not claims:
        raise HTTPException(status_code=401, detail="The identity provider did not return a verified profile.")

    email = str(claims.get("email") or claims.get("preferred_username") or "").strip().lower()
    subject = str(claims.get("sub") or "")
    if not email or "@" not in email or not subject:
        raise HTTPException(status_code=401, detail="The identity provider did not provide a usable account.")
    if provider == "google" and claims.get("email_verified") is not True:
        raise HTTPException(status_code=403, detail="Google must verify your email address before sign-in.")

    raw_code = await run_in_threadpool(_sign_in_and_issue_code, db, provider, subject, email)
    request.session.clear()
    redirect_url = f"{settings.frontend_url.rstrip('/')}/?{urlencode({'oauth_code': raw_code})}"
    return RedirectResponse(redirect_url, status_code=303)


@router.get("/google/callback")
async def google_callback(request: Request, db: Session = Depends(get_db)):
    try:
        return await _finish_oauth("google", request, db)
    except HTTPException as exc:
        settings = get_settings()
        return RedirectResponse(
            f"{settings.frontend_url.rstrip('/')}/?{urlencode({'oauth_error': exc.detail})}",
            status_code=303,
        )
    except Exception:
        settings = get_settings()
        return RedirectResponse(
            f"{settings.frontend_url.rstrip('/')}/?{urlencode({'oauth_error': 'Google sign-in failed. Please try again.'})}",
            status_code=303,
        )


@router.get("/microsoft/callback")
async def microsoft_callback(request: Request, db: Session = Depends(get_db)):
    try:
        return await _finish_oauth("microsoft", request, db)
    except HTTPException as exc:
        settings = get_settings()
        return RedirectResponse(
            f"{settings.frontend_url.rstrip('/')}/?{urlencode({'oauth_error': exc.detail})}",
            status_code=303,
        )
    except Exception:
        settings = get_settings()
        return RedirectResponse(
            f"{settings.frontend_url.rstrip('/')}/?{urlencode({'oauth_error': 'Microsoft sign-in failed. Please try again.'})}",
            status_code=303,
        )


@router.post("/oauth/exchange", response_model=TokenResponse)
def exchange_oauth_code(payload: OAuthExchangeRequest, db: Session = Depends(get_db)):
    code = payload.code
    if not 20 <= len(code) <= 200:
        raise HTTPException(status_code=400, detail="Invalid sign-in code.")
    user_id = OAuthRepository(db).consume_login_code(
        hashlib.sha256(code.encode()).hexdigest(), datetime.now(timezone.utc)
    )
    if not user_id:
        raise HTTPException(status_code=401, detail="Sign-in link expired or already used. Please try again.")
    user = UserRepository(db).get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Account not found.")
    return TokenResponse(access_token=create_access_token(user.id), user=UserResponse.model_validate(user))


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
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    settings = get_settings()
    attempts = LoginAttemptRepository(db)
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(minutes=settings.login_rate_window_minutes)
    source_ip = get_client_ip(request, settings)
    secret = settings.jwt_secret_key.encode("utf-8")
    email_fingerprint = hmac.new(
        secret, payload.email.strip().casefold().encode("utf-8"), sha256
    ).hexdigest()
    ip_fingerprint = hmac.new(secret, source_ip.encode("utf-8"), sha256).hexdigest()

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
    return TokenResponse(access_token=create_access_token(user.id), user=UserResponse.model_validate(user))
