from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Callable

from sqlalchemy.orm import Session

from app.domain.errors import DuplicateEventCode, EventHasBookings, EventNotFound, InvalidInput
from app.models import Event
from app.repositories.event_repository import EventRepository


def _as_utc(value: datetime) -> datetime:
    return value.astimezone(timezone.utc)


class EventService:
    def __init__(
        self,
        session: Session,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._session = session
        self._events = EventRepository(session)
        self._now = now or (lambda: datetime.now(timezone.utc))

    @staticmethod
    def _normalize(data: dict[str, Any]) -> dict[str, Any]:
        normalized = dict(data)
        normalized["code"] = str(normalized["code"]).strip().upper()
        normalized["name"] = str(normalized["name"]).strip()
        normalized["venue"] = str(normalized["venue"]).strip()
        if not normalized["code"] or not normalized["name"] or not normalized["venue"]:
            raise InvalidInput("code, name, and venue must not be blank")
        normalized["starts_at"] = _as_utc(normalized["starts_at"])
        normalized["price"] = Decimal(normalized["price"])
        return normalized

    def create(self, **data: Any) -> Event:
        try:
            normalized = self._normalize(data)
            if self._events.get_by_code(normalized["code"]) is not None:
                raise DuplicateEventCode("event code is already in use")
            event = self._events.add(Event(**normalized))
            self._session.commit()
            return event
        except Exception:
            self._session.rollback()
            raise

    def update(self, event_id: int, **data: Any) -> Event:
        try:
            event = self._events.get(event_id)
            if event is None:
                raise EventNotFound("event was not found")
            normalized = self._normalize(data)
            if self._events.get_by_code(normalized["code"], excluding_id=event_id):
                raise DuplicateEventCode("event code is already in use")
            for key, value in normalized.items():
                setattr(event, key, value)
            self._session.commit()
            return event
        except Exception:
            self._session.rollback()
            raise

    def delete(self, event_id: int) -> None:
        try:
            event = self._events.get(event_id)
            if event is None:
                raise EventNotFound("event was not found")
            if self._events.has_bookings(event_id):
                raise EventHasBookings("event with booking history cannot be deleted")
            self._events.delete(event)
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise

    def add_seats(self, event_id: int, seats: int) -> Event:
        from app.domain.ticket_rules import validate_seats_to_add

        try:
            validate_seats_to_add(seats)
            event = self._events.get(event_id)
            if event is None:
                raise EventNotFound("event was not found")
            event.seats_available += seats
            self._session.commit()
            return event
        except Exception:
            self._session.rollback()
            raise

    def list_upcoming(self) -> list[Event]:
        return self._events.list_upcoming(_as_utc(self._now()))

    def search(self, **filters: Any) -> list[Event]:
        if filters.get("date_from") is not None:
            filters["date_from"] = _as_utc(filters["date_from"])
        if filters.get("date_to") is not None:
            filters["date_to"] = _as_utc(filters["date_to"])
        return self._events.search(now=_as_utc(self._now()), **filters)