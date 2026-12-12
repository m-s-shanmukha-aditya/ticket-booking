from datetime import datetime, timezone
from typing import Callable

from sqlalchemy.orm import Session

from app.domain.cancellation import ensure_can_cancel
from app.domain.errors import BookingNotFound, EventNotFound
from app.domain.event_timing import ensure_event_bookable
from app.domain.pricing import calculate_total_price
from app.domain.ticket_rules import validate_ticket_count
from app.domain.enums import BookingStatus
from app.models import Booking
from app.repositories.booking_repository import BookingRepository
from app.repositories.event_repository import EventRepository


class BookingService:
    def __init__(
        self,
        session: Session,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._session = session
        self._bookings = BookingRepository(session)
        self._events = EventRepository(session)
        self._now = now or (lambda: datetime.now(timezone.utc))

    def book(self, *, user_id: int, event_id: int, tickets: int) -> Booking:
        try:
            event = self._events.get(event_id, for_update=True)
            if event is None:
                raise EventNotFound("event was not found")
            now = self._now()
            ensure_event_bookable(event.starts_at, now)
            validate_ticket_count(tickets, event.seats_available)
            booking = Booking(
                user_id=user_id,
                event_id=event_id,
                tickets=tickets,
                total_price=calculate_total_price(event.price, tickets),
                booked_at=now.astimezone(timezone.utc),
                status=BookingStatus.CONFIRMED,
            )
            self._bookings.add(booking)
            event.seats_available -= tickets
            self._session.commit()
            return booking
        except Exception:
            self._session.rollback()
            raise

    def cancel(self, *, booking_id: int, user_id: int) -> Booking:
        try:
            booking = self._bookings.get(booking_id)
            if booking is None:
                raise BookingNotFound("booking was not found")
            event = self._events.get(booking.event_id, for_update=True)
            if event is None:
                raise EventNotFound("event was not found")
            booking = self._bookings.get(booking_id, refresh=True)
            if booking is None:
                raise BookingNotFound("booking was not found")
            now = self._now()
            ensure_can_cancel(
                booking_user_id=booking.user_id,
                requesting_user_id=user_id,
                status=booking.status.value,
                event_starts_at=event.starts_at,
                now=now,
            )
            booking.status = BookingStatus.CANCELLED
            event.seats_available += booking.tickets
            self._session.commit()
            return booking
        except Exception:
            self._session.rollback()
            raise

    def for_user(self, user_id: int) -> list[Booking]:
        return self._bookings.for_user(user_id)