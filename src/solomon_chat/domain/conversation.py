from dataclasses import dataclass, field

from solomon_chat.domain.errors import InvalidConversationError
from solomon_chat.domain.message import Message

MAX_TITLE_LENGTH = 100
MAX_MESSAGES = 200


@dataclass
class Conversation:
    id: str
    owner_id: str
    title: str
    messages: list[Message] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.title = self._clean_title(self.title)

    @staticmethod
    def _clean_title(title: str) -> str:
        title = title.strip()
        if not title:
            raise InvalidConversationError("Title cannot be empty")
        if len(title) > MAX_TITLE_LENGTH:
            raise InvalidConversationError(
                f"Title is too long (max {MAX_TITLE_LENGTH} characters)"
            )
        return title

    def add_message(self, message: Message) -> None:
        if not isinstance(message, Message):
            raise InvalidConversationError("Only Message objects can be added")
        if len(self.messages) >= MAX_MESSAGES:
            raise InvalidConversationError(
                f"A conversation can have at most {MAX_MESSAGES} messages"
            )
        self.messages.append(message)

    def rename(self, new_title: str) -> None:
        self.title = self._clean_title(new_title)

    def belongs_to(self, user_id: str) -> bool:
        return self.owner_id == user_id