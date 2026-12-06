from sqlalchemy import select
from sqlalchemy.orm import Session

from solomon_chat.data.models import UserRecord


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_email(self, email: str) -> UserRecord | None:
        return self.db.scalar(select(UserRecord).where(UserRecord.email == email))

    def get_by_id(self, user_id: str) -> UserRecord | None:
        return self.db.get(UserRecord, user_id)

    def add(self, user: UserRecord) -> UserRecord:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
