from datetime import datetime, timedelta, timezone

import pytest

from app.domain.errors import EventAlreadyStarted
from app.domain.event_timing import ensure_event_bookable, has_started


NOW = datetime(2026, 12, 11, 15, 26, 45, tzinfo=timezone.utc)
IST = timezone(timedelta(hours=5, minutes=30))


@pytest.mark.parametrize(
    ("starts_at", "expected"),
    [
        (NOW, True),
        (NOW - timedelta(seconds=1), True),
        (NOW + timedelta(seconds=1), False),
    ],
)
def test_has_started_uses_start_time_inclusive_boundary(starts_at, expected):
    assert has_started(starts_at, NOW) is expected


@pytest.mark.parametrize(
    "starts_at",
    [
        datetime(2026, 12, 11, 15, 26, 45),
        datetime(2020, 1, 1, 9, 0, 0),  # changed: a clearly different naive value
    ],
)
def test_has_started_rejects_naive_start_time(starts_at):
    with pytest.raises(ValueError):
        has_started(starts_at, NOW)


def test_has_started_rejects_naive_now():
    with pytest.raises(ValueError):
        has_started(NOW + timedelta(seconds=1), datetime(2026, 12, 11, 15, 26, 45))


# NEW: compares real instants, not wall-clock fields.
def test_has_started_compares_instants_across_timezones():
    # 15:26:45 UTC is 20:56:45 IST, so this is the same instant as NOW.
    same_instant_ist = datetime(2026, 12, 11, 20, 56, 45, tzinfo=IST)
    assert has_started(same_instant_ist, NOW) is True
    assert has_started(same_instant_ist + timedelta(seconds=1), NOW) is False


def test_ensure_event_bookable_allows_event_one_second_in_future():
    ensure_event_bookable(NOW + timedelta(seconds=1), NOW)


def test_ensure_event_bookable_rejects_event_that_starts_at_now():
    with pytest.raises(EventAlreadyStarted):
        ensure_event_bookable(NOW, NOW)


# NEW: an event that began long ago cannot be booked.
def test_ensure_event_bookable_rejects_event_that_started_an_hour_ago():
    with pytest.raises(EventAlreadyStarted):
        ensure_event_bookable(NOW - timedelta(hours=1), NOW)