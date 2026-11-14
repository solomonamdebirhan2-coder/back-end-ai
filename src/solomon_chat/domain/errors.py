class DomainError(Exception):
    """Base class for all errors that break a business rule."""


class InvalidMessageError(DomainError):
    """Raised when a message breaks a message rule."""