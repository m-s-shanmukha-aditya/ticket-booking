from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.domain.enums import BookingStatus, Category, Role
from app.models import Booking, Event, User


def test_user_round_trips_through_the_database(db_session, make_user):
    user = make_user()
    db_session.add(user)
    db_session.commit()
    db_session.expunge_all()

    saved = db_session.get(User, user.id)

    assert saved is not None
    assert saved.name == "Alice"
    assert saved.email == "alice@example.com"
    assert saved.password_hash == "hashed-password"
    assert saved.role == Role.USER


def test_event_round_trips_timezone_and_exact_decimal(db_session, make_event):
    starts_at = datetime(2030, 1, 1, 20, 0, tzinfo=timezone(timedelta(hours=2)))
    event = make_event(starts_at=starts_at)
    db_session.add(event)
    db_session.commit()
    db_session.expunge_all()

    saved = db_session.get(Event, event.id)

    assert saved is not None
    assert saved.starts_at.tzinfo is not None
    assert saved.starts_at.utcoffset() == timezone.utc.utcoffset(saved.starts_at)
    assert saved.starts_at == starts_at.astimezone(timezone.utc)
    assert saved.price == Decimal("10.50")
    assert saved.price.as_tuple().exponent == -2


def test_event_normalizes_code_on_persistence(db_session, make_event):
    db_session.add(make_event(code=" evt-001 "))
    db_session.commit()

    saved = db_session.query(Event).one()

    assert saved.code == "EVT-001"


def test_booking_round_trips_through_the_database(db_session, make_user, make_event, make_booking):
    user = make_user()
    event = make_event()
    booking = make_booking(user=user, event=event)
    db_session.add_all([user, event, booking])
    db_session.commit()
    db_session.expunge_all()

    saved = db_session.get(Booking, booking.id)

    assert saved is not None
    assert saved.user_id == user.id
    assert saved.event_id == event.id
    assert saved.tickets == 2
    assert saved.total_price == Decimal("21.00")
    assert saved.status == BookingStatus.CONFIRMED


def test_duplicate_event_code_is_rejected(db_session, make_event):
    db_session.add_all([make_event(code="EVT-001"), make_event(code="EVT-001")])

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_duplicate_email_differing_only_in_case_is_rejected(db_session, make_user):
    db_session.add_all(
        [
            make_user(email="alice@example.com"),
            make_user(email="ALICE@example.com"),
        ]
    )

    with pytest.raises(IntegrityError):
        db_session.flush()


@pytest.mark.parametrize(
    ("price", "seats_available"),
    [
        (Decimal("-0.01"), 10),
        (Decimal("10.50"), -1),
    ],
    ids=["negative-price", "negative-seats"],
)
def test_event_rejects_negative_numeric_values(
    db_session,
    make_event,
    price,
    seats_available,
):
    db_session.add(make_event(price=price, seats_available=seats_available))

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_booking_rejects_zero_tickets(db_session, make_user, make_event, make_booking):
    user = make_user()
    event = make_event()
    db_session.add_all(
        [
            user,
            event,
            make_booking(user=user, event=event, tickets=0),
        ]
    )

    with pytest.raises(IntegrityError):
        db_session.flush()


@pytest.mark.parametrize(
    ("table", "columns", "values"),
    [
        ("users", "name, email, password_hash, role", ("Alice", "alice@example.com", "hash", "owner")),
        (
            "events",
            "code, name, venue, category, starts_at, price, seats_available",
            ("EVT-001", "Concert", "Hall", "festival", datetime(2030, 1, 1, tzinfo=timezone.utc), 10.50, 10),
        ),
    ],
    ids=["invalid-role", "invalid-category"],
)
def test_enum_columns_reject_values_outside_the_allowed_set(
    db_session,
    table,
    columns,
    values,
):
    statement = text(
        f'INSERT INTO "{table}" ({columns}) VALUES ({", ".join(f":value_{index}" for index in range(len(values)))})'
    )
    params = {f"value_{index}": value for index, value in enumerate(values)}

    with pytest.raises(IntegrityError):
        db_session.execute(statement, params)


def test_booking_rejects_an_invalid_status(db_session, make_user, make_event):
    user = make_user()
    event = make_event()
    db_session.add_all([user, event])
    db_session.flush()
    db_session.execute(
        text(
            """
            INSERT INTO bookings
                (user_id, event_id, tickets, total_price, booked_at, status)
            VALUES
                (:user_id, :event_id, 1, 10.50, :booked_at, 'pending')
            """
        ),
        {
            "user_id": user.id,
            "event_id": event.id,
            "booked_at": datetime(2030, 1, 1, tzinfo=timezone.utc),
        },
    )

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_booking_rejects_a_missing_user(db_session, make_event):
    event = make_event()
    db_session.add(event)
    db_session.flush()
    db_session.add(
        Booking(
            user_id=999999,
            event_id=event.id,
            tickets=1,
            total_price=Decimal("10.50"),
            booked_at=datetime(2030, 1, 1, tzinfo=timezone.utc),
            status=BookingStatus.CONFIRMED,
        )
    )

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_booking_rejects_a_missing_event(db_session, make_user):
    user = make_user()
    db_session.add(user)
    db_session.flush()
    db_session.add(
        Booking(
            user_id=user.id,
            event_id=999999,
            tickets=1,
            total_price=Decimal("10.50"),
            booked_at=datetime(2030, 1, 1, tzinfo=timezone.utc),
            status=BookingStatus.CONFIRMED,
        )
    )

    with pytest.raises(IntegrityError):
        db_session.flush()


def test_deleting_an_event_with_bookings_is_rejected(
    db_session,
    make_user,
    make_event,
    make_booking,
):
    user = make_user()
    event = make_event()
    booking = make_booking(user=user, event=event)
    db_session.add_all([user, event, booking])
    db_session.commit()

    db_session.execute(delete(Event).where(Event.id == event.id))

    with pytest.raises(IntegrityError):
        db_session.flush()
