class DomainError(Exception):
    """Base class for all errors that break a business rule."""


class InvalidMessageError(DomainError):
    """Raised when a message breaks a message rule."""
class InvalidConversationError(DomainError):
    """Raised when a conversation breaks a conversation rule."""
class InvalidUserError(DomainError):
    """Raised when a user breaks a user rule."""