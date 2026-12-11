from datetime import datetime

from app.domain.errors import (
    BookingAlreadyCancelled,
    NotBookingOwner,
)
from app.domain.event_timing import ensure_event_bookable


def ensure_can_cancel(
    booking_user_id: str,
    requesting_user_id: str,
    status: str,
    event_starts_at: datetime,
    now: datetime,
) -> None:
    """Enforce owner, status, and event timing rules in that precedence order."""
    if booking_user_id != requesting_user_id:
        raise NotBookingOwner("only the booking owner can cancel the booking")
    if status == "cancelled":
        raise BookingAlreadyCancelled("booking is already cancelled")
    ensure_event_bookable(event_starts_at, now)
