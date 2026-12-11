import pytest

from app.domain.errors import (
    InsufficientSeats,
    InvalidSeatCount,
    InvalidTicketCount,
)
from app.domain.ticket_rules import validate_seats_to_add, validate_ticket_count


@pytest.mark.parametrize("tickets", [0, -1, 2.0, True, "2", None])
def test_rejects_invalid_ticket_counts(tickets):
    with pytest.raises(InvalidTicketCount):
        validate_ticket_count(tickets, seats_available=3)


def test_accepts_one_ticket():
    validate_ticket_count(1, seats_available=3)


def test_accepts_ticket_count_equal_to_seats_available():
    validate_ticket_count(3, seats_available=3)


def test_rejects_ticket_count_one_above_seats_available():
    with pytest.raises(InsufficientSeats):
        validate_ticket_count(4, seats_available=3)


@pytest.mark.parametrize("seats", [0, -1, 1.0, True, "1", None])
def test_rejects_invalid_seats_to_add(seats):
    with pytest.raises(InvalidSeatCount):
        validate_seats_to_add(seats)


def test_accepts_one_seat_to_add():
    validate_seats_to_add(1)
