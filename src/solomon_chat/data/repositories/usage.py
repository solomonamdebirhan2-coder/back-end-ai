from datetime import datetime

from sqlalchemy import func, select

from solomon_chat.data.models import UsageRecord


class UsageRepository:
    def __init__(self, db):
        self.db = db

    def add(self, record: UsageRecord) -> UsageRecord:
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def finish(
        self,
        record: UsageRecord,
        *,
        status: str,
        output_chars: int = 0,
        error_code: str | None = None,
    ) -> UsageRecord:
        record.status = status
        record.output_chars = output_chars
        record.error_code = error_code
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def count_since(self, user_id: str, since: datetime) -> int:
        statement = (
            select(func.count())
            .select_from(UsageRecord)
            .where(UsageRecord.user_id == user_id, UsageRecord.created_at >= since)
        )
        return self.db.scalar(statement) or 0

    def input_chars_since(self, user_id: str, since: datetime) -> int:
        statement = select(func.coalesce(func.sum(UsageRecord.input_chars), 0)).where(
            UsageRecord.user_id == user_id,
            UsageRecord.created_at >= since,
        )
        return self.db.scalar(statement) or 0
