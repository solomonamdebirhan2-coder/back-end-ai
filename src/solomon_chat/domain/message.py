from dataclasses import dataclass

from solomon_chat.domain.errors import InvalidMessageError

ALLOWED_ROLES = {"user", "assistant"}
MAX_CONTENT_LENGTH = 4000


@dataclass
class Message:
    role: str
    content: str

    def __post_init__(self) -> None:
        if self.role not in ALLOWED_ROLES:
            raise InvalidMessageError(f"Invalid role: {self.role!r}")

        self.content = self.content.strip()

        if not self.content:
            raise InvalidMessageError("Message content cannot be empty")
        if len(self.content) > MAX_CONTENT_LENGTH:
            raise InvalidMessageError(
                f"Message is too long (max {MAX_CONTENT_LENGTH} characters)"
            )