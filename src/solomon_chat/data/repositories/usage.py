from datetime import datetime
from decimal import Decimal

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
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        cost_usd: Decimal | None = None,
        error_code: str | None = None,
    ) -> UsageRecord:
        record.status = status
        record.output_chars = output_chars
        record.input_tokens = input_tokens
        record.output_tokens = output_tokens
        record.cost_usd = cost_usd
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

    def token_usage_since(self, user_id: str, since: datetime) -> tuple[int, int, int]:
        statement = select(
            func.coalesce(func.sum(UsageRecord.input_tokens), 0),
            func.coalesce(func.sum(UsageRecord.output_tokens), 0),
            func.count().filter(
                UsageRecord.status == "success",
                UsageRecord.input_tokens.is_(None),
            ),
        ).where(
            UsageRecord.user_id == user_id,
            UsageRecord.created_at >= since,
        )
        input_tokens, output_tokens, unavailable = self.db.execute(statement).one()
        return int(input_tokens), int(output_tokens), int(unavailable)

    def cost_summary_since(self, user_id: str, since: datetime) -> tuple[Decimal, int]:
        statement = select(
            func.coalesce(func.sum(UsageRecord.cost_usd), 0),
            func.count().filter(
                UsageRecord.status == "success",
                UsageRecord.cost_usd.is_(None),
            ),
        ).where(
            UsageRecord.user_id == user_id,
            UsageRecord.created_at >= since,
        )
        total_cost, unavailable = self.db.execute(statement).one()
        return Decimal(total_cost).normalize(), int(unavailable)
