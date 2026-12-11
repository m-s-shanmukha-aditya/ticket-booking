from datetime import datetime

from app.domain.errors import EventAlreadyStarted


def has_started(starts_at: datetime, now: datetime) -> bool:
    """Return whether an event has started, including the exact start instant."""
    if starts_at.tzinfo is None or starts_at.utcoffset() is None:
        raise ValueError("starts_at must be timezone-aware")
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    return starts_at <= now


def ensure_event_bookable(starts_at: datetime, now: datetime) -> None:
    """Enforce that an event has not yet started."""
    if has_started(starts_at, now):
        raise EventAlreadyStarted("event has already started")
