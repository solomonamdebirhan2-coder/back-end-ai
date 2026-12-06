from solomon_chat.data.models import UsageRecord


class UsageRepository:
    def __init__(self, db):
        self.db = db

    def add(self, record: UsageRecord) -> UsageRecord:
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record
