from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from solomon_chat.data.models import OAuthLoginCodeRecord, UserIdentityRecord


class OAuthRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_identity(self, provider: str, subject: str) -> UserIdentityRecord | None:
        return self.db.scalar(
            select(UserIdentityRecord).where(
                UserIdentityRecord.provider == provider,
                UserIdentityRecord.subject == subject,
            )
        )

    def add_identity(self, identity: UserIdentityRecord) -> None:
        self.db.add(identity)
        self.db.flush()

    def add_login_code(self, code: OAuthLoginCodeRecord) -> None:
        self.db.add(code)
        self.db.commit()

    def consume_login_code(self, code_hash: str, now: datetime) -> str | None:
        code = self.db.scalar(
            select(OAuthLoginCodeRecord)
            .where(OAuthLoginCodeRecord.code_hash == code_hash)
            .with_for_update()
        )
        expires_at = code.expires_at if code is not None else None
        if expires_at is not None and expires_at.tzinfo is None:
            from datetime import timezone
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if code is None or expires_at <= now:
            if code is not None:
                self.db.delete(code)
                self.db.commit()
            return None
        user_id = code.user_id
        self.db.delete(code)
        self.db.commit()
        return user_id
