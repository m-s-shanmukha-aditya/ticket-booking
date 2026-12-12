class DomainError(Exception):
    """Base class for expected business-rule failures."""


class EmailAlreadyRegistered(DomainError):
    """Raised when an email address is already registered."""


class InvalidTicketCount(DomainError):
    """Raised when the requested ticket count is not a positive whole number."""


class InsufficientSeats(DomainError):
    """Raised when the requested tickets exceed available seats."""


class InvalidSeatCount(DomainError):
    """Raised when the number of seats to add is not a positive whole number."""


class EventAlreadyStarted(DomainError):
    """Raised when an operation requires an event that has not started."""


class NotBookingOwner(DomainError):
    """Raised when a user attempts to cancel another user's booking."""


class BookingAlreadyCancelled(DomainError):
    """Raised when cancellation is requested for an already cancelled booking."""


class InvalidToken(DomainError):
    """Raised when an access token is invalid or cannot be trusted."""
