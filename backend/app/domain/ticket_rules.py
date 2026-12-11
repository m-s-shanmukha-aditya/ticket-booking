from app.domain.errors import (
    InsufficientSeats,
    InvalidSeatCount,
    InvalidTicketCount,
)


def validate_ticket_count(tickets: int, seats_available: int) -> None:
    """Enforce that tickets is a positive real integer within available seats."""
    if type(tickets) is not int or tickets < 1:
        raise InvalidTicketCount("tickets must be a whole number greater than or equal to 1")
    if tickets > seats_available:
        raise InsufficientSeats("tickets exceed the number of seats available")


def validate_seats_to_add(seats: int) -> None:
    """Enforce that seats to add is a positive real integer."""
    if type(seats) is not int or seats < 1:
        raise InvalidSeatCount("seats must be a whole number greater than or equal to 1")
