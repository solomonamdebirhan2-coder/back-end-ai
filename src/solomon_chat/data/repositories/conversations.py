from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from solomon_chat.data.models import ConversationRecord


class ConversationRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_for_user(self, user_id: str) -> list[ConversationRecord]:
        statement = (
            select(ConversationRecord)
            .where(ConversationRecord.owner_id == user_id)
            .order_by(ConversationRecord.updated_at.desc())
        )
        return list(self.db.scalars(statement))

    def get_for_user(self, conversation_id: str, user_id: str) -> ConversationRecord | None:
        statement = (
            select(ConversationRecord)
            .options(selectinload(ConversationRecord.messages))
            .where(
                ConversationRecord.id == conversation_id,
                ConversationRecord.owner_id == user_id,
            )
        )
        return self.db.scalar(statement)

    def add(self, conversation: ConversationRecord) -> ConversationRecord:
        self.db.add(conversation)
        self.db.commit()
        self.db.refresh(conversation)
        return conversation

    def delete(self, conversation: ConversationRecord) -> None:
        self.db.delete(conversation)
        self.db.commit()
