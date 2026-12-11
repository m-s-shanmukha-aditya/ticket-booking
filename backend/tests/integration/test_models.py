from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.domain.enums import BookingStatus, Role
from app.models import Booking, Event, User

# PostgreSQL error codes (SQLSTATE)
UNIQUE_VIOLATION = "23505"
CHECK_VIOLATION = "23514"
FOREIGN_KEY_VIOLATION = "23503"
RESTRICT_VIOLATION = "23001"

BOOKED_AT = datetime(2030, 1, 1, tzinfo=timezone.utc)


def sqlstate_of(error_info) -> str:
    """Return the PostgreSQL error code behind a caught IntegrityError."""
    return error_info.value.orig.sqlstate


# --- Round trips -------------------------------------------------------------


def test_user_round_trips_through_the_database(db_session, make_user):
    user = make_user()
    db_session.add(user)
    db_session.commit()
    user_id = user.id
    db_session.expunge_all()

    saved = db_session.get(User, user_id)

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
    event_id = event.id
    db_session.expunge_all()

    saved = db_session.get(Event, event_id)

    assert saved is not None
    assert saved.starts_at.tzinfo is not None
    # Comparing aware datetimes compares the instant, whatever offset it comes back in.
    assert saved.starts_at == starts_at
    assert saved.price == Decimal("10.50")
    assert saved.price.as_tuple().exponent == -2


def test_booking_round_trips_through_the_database(
    db_session, make_user, make_event, make_booking
):
    user = make_user()
    event = make_event()
    booking = make_booking(user=user, event=event)
    db_session.add_all([user, event, booking])
    db_session.commit()
    user_id, event_id, booking_id = user.id, event.id, booking.id
    db_session.expunge_all()

    saved = db_session.get(Booking, booking_id)

    assert saved is not None
    assert saved.user_id == user_id
    assert saved.event_id == event_id
    assert saved.tickets == 2
    assert saved.total_price == Decimal("21.00")
    assert saved.status == BookingStatus.CONFIRMED


# --- Uniqueness --------------------------------------------------------------


def test_duplicate_event_code_is_rejected(db_session, make_event):
    db_session.add_all([make_event(code="EVT-001"), make_event(code="EVT-001")])

    with pytest.raises(IntegrityError) as error:
        db_session.flush()

    assert sqlstate_of(error) == UNIQUE_VIOLATION


def test_duplicate_email_differing_only_in_case_is_rejected(db_session, make_user):
    db_session.add_all(
        [
            make_user(email="alice@example.com"),
            make_user(email="ALICE@example.com"),
        ]
    )

    with pytest.raises(IntegrityError) as error:
        db_session.flush()

    assert sqlstate_of(error) == UNIQUE_VIOLATION


# --- Numeric constraints -----------------------------------------------------


@pytest.mark.parametrize(
    ("price", "seats_available"),
    [
        (Decimal("-0.01"), 10),
        (Decimal("10.50"), -1),
    ],
    ids=["negative-price", "negative-seats"],
)
def test_event_rejects_negative_numeric_values(
    db_session, make_event, price, seats_available
):
    db_session.add(make_event(price=price, seats_available=seats_available))

    with pytest.raises(IntegrityError) as error:
        db_session.flush()

    assert sqlstate_of(error) == CHECK_VIOLATION


@pytest.mark.parametrize(
    ("price", "seats_available"),
    [
        (Decimal("0.00"), 10),  # free event
        (Decimal("10.50"), 0),  # sold out
    ],
    ids=["free-event", "sold-out"],
)
def test_event_allows_zero_price_and_zero_seats(
    db_session, make_event, price, seats_available
):
    db_session.add(make_event(price=price, seats_available=seats_available))

    db_session.flush()  # must not raise


@pytest.mark.parametrize("tickets", [0, -1], ids=["zero", "negative"])
def test_booking_rejects_fewer_than_one_ticket(
    db_session, make_user, make_event, make_booking, tickets
):
    user = make_user()
    event = make_event()
    db_session.add_all([user, event, make_booking(user=user, event=event, tickets=tickets)])

    with pytest.raises(IntegrityError) as error:
        db_session.flush()

    assert sqlstate_of(error) == CHECK_VIOLATION


# --- Enum CHECK constraints (raw SQL bypasses the Python enums) ---------------


def test_user_role_outside_the_allowed_set_is_rejected(db_session):
    with pytest.raises(IntegrityError) as error:
        db_session.execute(
            text(
                "INSERT INTO users (name, email, password_hash, role) "
                "VALUES ('Alice', 'alice@example.com', 'hash', 'owner')"
            )
        )

    assert sqlstate_of(error) == CHECK_VIOLATION


def test_event_category_outside_the_allowed_set_is_rejected(db_session):
    with pytest.raises(IntegrityError) as error:
        db_session.execute(
            text(
                "INSERT INTO events "
                "(code, name, venue, category, starts_at, price, seats_available) "
                "VALUES ('EVT-001', 'Show', 'Hall', 'festival', :starts_at, 10.50, 10)"
            ),
            {"starts_at": BOOKED_AT},
        )

    assert sqlstate_of(error) == CHECK_VIOLATION


def test_booking_status_outside_the_allowed_set_is_rejected(
    db_session, make_user, make_event
):
    user = make_user()
    event = make_event()
    db_session.add_all([user, event])
    db_session.flush()

    with pytest.raises(IntegrityError) as error:
        db_session.execute(
            text(
                "INSERT INTO bookings "
                "(user_id, event_id, tickets, total_price, booked_at, status) "
                "VALUES (:user_id, :event_id, 1, 10.50, :booked_at, 'pending')"
            ),
            {"user_id": user.id, "event_id": event.id, "booked_at": BOOKED_AT},
        )

    assert sqlstate_of(error) == CHECK_VIOLATION


# --- Foreign keys ------------------------------------------------------------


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
            booked_at=BOOKED_AT,
            status=BookingStatus.CONFIRMED,
        )
    )

    with pytest.raises(IntegrityError) as error:
        db_session.flush()

    assert sqlstate_of(error) == FOREIGN_KEY_VIOLATION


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
            booked_at=BOOKED_AT,
            status=BookingStatus.CONFIRMED,
        )
    )

    with pytest.raises(IntegrityError) as error:
        db_session.flush()

    assert sqlstate_of(error) == FOREIGN_KEY_VIOLATION


def test_deleting_an_event_with_bookings_is_rejected(
    db_session, make_user, make_event, make_booking
):
    user = make_user()
    event = make_event()
    db_session.add_all([user, event, make_booking(user=user, event=event)])
    db_session.commit()
    event_id = event.id

    with pytest.raises(IntegrityError) as error:
        db_session.execute(delete(Event).where(Event.id == event_id))

    assert sqlstate_of(error) in {FOREIGN_KEY_VIOLATION, RESTRICT_VIOLATION}


def test_deleting_a_user_with_bookings_is_rejected(
    db_session, make_user, make_event, make_booking
):
    user = make_user()
    event = make_event()
    db_session.add_all([user, event, make_booking(user=user, event=event)])
    db_session.commit()
    user_id = user.id

    with pytest.raises(IntegrityError) as error:
        db_session.execute(delete(User).where(User.id == user_id))

    assert sqlstate_of(error) in {FOREIGN_KEY_VIOLATION, RESTRICT_VIOLATION}