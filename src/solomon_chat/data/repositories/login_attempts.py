from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from solomon_chat.data.models import LoginAttemptRecord


class LoginAttemptRepository:
    def __init__(self, db: Session):
        self.db = db

    def cleanup_before(self, cutoff: datetime) -> None:
        self.db.execute(
            delete(LoginAttemptRecord).where(
                LoginAttemptRecord.created_at < cutoff
            )
        )
        self.db.commit()

    def count_email_failures_since(
        self, email_fingerprint: str, since: datetime
    ) -> int:
        statement = (
            select(func.count())
            .select_from(LoginAttemptRecord)
            .where(
                LoginAttemptRecord.email_fingerprint == email_fingerprint,
                LoginAttemptRecord.succeeded.is_(False),
                LoginAttemptRecord.created_at >= since,
            )
        )
        return self.db.scalar(statement) or 0

    def count_ip_failures_since(self, ip_fingerprint: str, since: datetime) -> int:
        statement = (
            select(func.count())
            .select_from(LoginAttemptRecord)
            .where(
                LoginAttemptRecord.ip_fingerprint == ip_fingerprint,
                LoginAttemptRecord.succeeded.is_(False),
                LoginAttemptRecord.created_at >= since,
            )
        )
        return self.db.scalar(statement) or 0

    def record(
        self,
        email_fingerprint: str,
        ip_fingerprint: str,
        *,
        succeeded: bool,
    ) -> LoginAttemptRecord:
        from uuid import uuid4

        attempt = LoginAttemptRecord(
            id=str(uuid4()),
            email_fingerprint=email_fingerprint,
            ip_fingerprint=ip_fingerprint,
            succeeded=succeeded,
        )
        self.db.add(attempt)
        self.db.commit()
        return attempt

    def clear_email_failures(self, email_fingerprint: str) -> None:
        self.db.execute(
            delete(LoginAttemptRecord).where(
                LoginAttemptRecord.email_fingerprint == email_fingerprint,
                LoginAttemptRecord.succeeded.is_(False),
            )
        )
        self.db.commit()
