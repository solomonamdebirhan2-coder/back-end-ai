from dataclasses import dataclass, field

from solomon_chat.domain.errors import InvalidUserError

MAX_EMAIL_LENGTH = 254
MAX_LOCAL_LENGTH = 64


@dataclass
class User:
    id: str
    email: str
    password_hash: str = field(repr=False)

    def __post_init__(self) -> None:
        if not self.id.strip():
            raise InvalidUserError("User id cannot be empty")
        self.email = self._clean_email(self.email)
        if not self.password_hash.strip():
            raise InvalidUserError("Password hash cannot be empty")

    @staticmethod
    def _clean_email(email: str) -> str:
        email = email.strip().lower()
        if not email or len(email) > MAX_EMAIL_LENGTH:
            raise InvalidUserError("Invalid email address")
        if email.count("@") != 1 or any(c.isspace() for c in email):
            raise InvalidUserError("Invalid email address")
        local, domain = email.split("@")
        if not local or len(local) > MAX_LOCAL_LENGTH:
            raise InvalidUserError("Invalid email address")
        if "." not in domain or domain.startswith(".") or domain.endswith("."):
            raise InvalidUserError("Invalid email address")
        return email