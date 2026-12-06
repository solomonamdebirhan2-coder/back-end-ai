from solomon_chat.data.models import MessageRecord


class MessageRepository:
    def __init__(self, db):
        self.db = db

    def add_one(self, message: MessageRecord) -> MessageRecord:
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message

    def add_pair(self, user_message: MessageRecord, assistant_message: MessageRecord) -> None:
        self.db.add_all([user_message, assistant_message])
        self.db.commit()
        self.db.refresh(user_message)
        self.db.refresh(assistant_message)
