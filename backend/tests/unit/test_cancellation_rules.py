from datetime import datetime, timedelta, timezone

import pytest

from app.domain.cancellation import ensure_can_cancel
from app.domain.errors import (
    BookingAlreadyCancelled,
    EventAlreadyStarted,
    NotBookingOwner,
)


NOW = datetime(2026, 12, 11, 15, 26, 45, tzinfo=timezone.utc)
OWNER_ID = "owner-1"
OTHER_USER_ID = "other-user"


def test_owner_can_cancel_confirmed_booking_before_event_starts():
    ensure_can_cancel(
        booking_user_id=OWNER_ID,
        requesting_user_id=OWNER_ID,
        status="confirmed",
        event_starts_at=NOW + timedelta(seconds=1),
        now=NOW,
    )


def test_non_owner_cannot_cancel_booking():
    with pytest.raises(NotBookingOwner):
        ensure_can_cancel(
            booking_user_id=OWNER_ID,
            requesting_user_id=OTHER_USER_ID,
            status="confirmed",
            event_starts_at=NOW + timedelta(seconds=1),
            now=NOW,
        )


def test_owner_cannot_cancel_already_cancelled_booking():
    with pytest.raises(BookingAlreadyCancelled):
        ensure_can_cancel(
            booking_user_id=OWNER_ID,
            requesting_user_id=OWNER_ID,
            status="cancelled",
            event_starts_at=NOW + timedelta(seconds=1),
            now=NOW,
        )


def test_owner_cannot_cancel_started_event():
    with pytest.raises(EventAlreadyStarted):
        ensure_can_cancel(
            booking_user_id=OWNER_ID,
            requesting_user_id=OWNER_ID,
            status="confirmed",
            event_starts_at=NOW,
            now=NOW,
        )


def test_owner_check_takes_precedence_over_cancelled_status():
    with pytest.raises(NotBookingOwner):
        ensure_can_cancel(
            booking_user_id=OWNER_ID,
            requesting_user_id=OTHER_USER_ID,
            status="cancelled",
            event_starts_at=NOW + timedelta(seconds=1),
            now=NOW,
        )


def test_cancelled_status_check_takes_precedence_over_started_event():
    with pytest.raises(BookingAlreadyCancelled):
        ensure_can_cancel(
            booking_user_id=OWNER_ID,
            requesting_user_id=OWNER_ID,
            status="cancelled",
            event_starts_at=NOW,
            now=NOW,
        )
