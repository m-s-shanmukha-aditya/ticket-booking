from datetime import datetime
from decimal import Decimal

from sqlalchemy import exists, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.errors import DuplicateEventCode
from app.models import Booking, Event


class EventRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, event: Event) -> Event:
        try:
            with self._session.begin_nested():
                self._session.add(event)
                self._session.flush()
        except IntegrityError as error:
            constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
            if constraint == "events_code_key":
                raise DuplicateEventCode("event code is already in use") from error
            raise
        return event

    def get(self, event_id: int, *, for_update: bool = False) -> Event | None:
        statement = select(Event).where(Event.id == event_id)
        if for_update:
            statement = statement.with_for_update()
        return self._session.scalar(statement)

    def get_by_code(self, code: str, *, excluding_id: int | None = None) -> Event | None:
        statement = select(Event).where(func.upper(Event.code) == code.upper())
        if excluding_id is not None:
            statement = statement.where(Event.id != excluding_id)
        return self._session.scalar(statement)

    def has_bookings(self, event_id: int) -> bool:
        return bool(
            self._session.scalar(
                select(exists().where(Booking.event_id == event_id))
            )
        )

    def list_upcoming(self, now: datetime) -> list[Event]:
        statement = (
            select(Event)
            .where(Event.starts_at > now)
            .order_by(Event.starts_at, Event.id)
        )
        return list(self._session.scalars(statement))

    def search(
        self,
        *,
        now: datetime,
        name: str | None = None,
        venue: str | None = None,
        category: object | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        price_min: Decimal | None = None,
        price_max: Decimal | None = None,
    ) -> list[Event]:
        statement = select(Event).where(Event.starts_at > now)
        if name:
            statement = statement.where(Event.name.ilike(f"%{name}%"))
        if venue:
            statement = statement.where(Event.venue.ilike(f"%{venue}%"))
        if category is not None:
            statement = statement.where(Event.category == category)
        if date_from is not None:
            statement = statement.where(Event.starts_at >= date_from)
        if date_to is not None:
            statement = statement.where(Event.starts_at <= date_to)
        if price_min is not None:
            statement = statement.where(Event.price >= price_min)
        if price_max is not None:
            statement = statement.where(Event.price <= price_max)
        statement = statement.order_by(Event.starts_at, Event.id)
        return list(self._session.scalars(statement))

    def delete(self, event: Event) -> None:
        self._session.delete(event)