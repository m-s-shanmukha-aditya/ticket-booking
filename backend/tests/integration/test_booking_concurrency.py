from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier

from sqlalchemy import func, select


def test_concurrent_bookings_never_oversell_seats(
    db_session, engine, make_user, make_event
):
    from app.database import make_session_factory
    from app.domain.enums import BookingStatus
    from app.models import Booking, Event
    from app.services.booking_service import BookingService

    user = make_user()
    event = make_event(seats_available=5)
    db_session.add_all([user, event])
    db_session.commit()
    user_id = user.id
    event_id = event.id
    now = datetime.now(timezone.utc)
    session_factory = make_session_factory(engine)
    barrier = Barrier(10)

    def book_once():
        session = session_factory()
        try:
            barrier.wait()
            try:
                booking = BookingService(session, now=lambda: now).book(
                    user_id=user_id,
                    event_id=event_id,
                    tickets=1,
                )
                return ("booked", booking.id)
            except Exception as error:
                return ("rejected", type(error).__name__)
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=10) as executor:
        outcomes = list(executor.map(lambda _: book_once(), range(10)))

    db_session.expire_all()
    confirmed_count = db_session.scalar(
        select(func.count()).select_from(Booking).where(
            Booking.event_id == event_id,
            Booking.status == BookingStatus.CONFIRMED,
        )
    )
    persisted_event = db_session.get(Event, event_id)

    assert sum(outcome[0] == "booked" for outcome in outcomes) == 5
    assert sum(outcome == ("rejected", "InsufficientSeats") for outcome in outcomes) == 5
    assert confirmed_count == 5
    assert persisted_event.seats_available == 0


def test_concurrent_cancellation_restores_seats_exactly_once(
    db_session, engine, make_user, make_event, make_booking
):
    from app.database import make_session_factory
    from app.domain.enums import BookingStatus
    from app.models import Booking, Event
    from app.services.booking_service import BookingService

    user = make_user()
    event = make_event(seats_available=3)
    booking = make_booking(user=user, event=event, tickets=2)
    db_session.add_all([user, event, booking])
    db_session.commit()
    user_id = user.id
    event_id = event.id
    booking_id = booking.id
    session_factory = make_session_factory(engine)
    barrier = Barrier(2)

    def cancel_once():
        session = session_factory()
        try:
            barrier.wait()
            try:
                result = BookingService(
                    session,
                    now=lambda: datetime.now(timezone.utc),
                ).cancel(booking_id=booking_id, user_id=user_id)
                return ("cancelled", result.id)
            except Exception as error:
                return ("rejected", type(error).__name__)
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(lambda _: cancel_once(), range(2)))

    db_session.expire_all()
    persisted_event = db_session.get(Event, event_id)
    persisted_booking = db_session.get(Booking, booking_id)

    assert sum(outcome[0] == "cancelled" for outcome in outcomes) == 1
    assert sum(outcome == ("rejected", "BookingAlreadyCancelled") for outcome in outcomes) == 1
    assert persisted_booking.status is BookingStatus.CANCELLED
    assert persisted_event.seats_available == 5


def test_booking_is_rejected_at_the_exact_event_start_injected_time(
    db_session, make_user, make_event
):
    from app.models import Event
    from app.services.booking_service import BookingService

    now = datetime.now(timezone.utc)
    user = make_user()
    event = make_event(starts_at=now, seats_available=2)
    db_session.add_all([user, event])
    db_session.commit()
    user_id = user.id
    event_id = event.id

    try:
        BookingService(db_session, now=lambda: now).book(
            user_id=user_id,
            event_id=event_id,
            tickets=1,
        )
    except Exception as error:
        assert type(error).__name__ == "EventAlreadyStarted"
    else:
        raise AssertionError("booking at starts_at == now must be rejected")

    db_session.expire_all()
    persisted_event = db_session.get(Event, event_id)
    assert persisted_event.seats_available == 2