from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest


def test_booking_snapshots_price_and_reduces_available_seats(
    client, register_and_login, admin_headers, db_session, make_event
):
    event = make_event(price=Decimal("12.35"), seats_available=5)
    db_session.add(event)
    db_session.commit()
    headers = register_and_login()

    response = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 2},
        headers=headers,
    )
    updated_event = client.put(
        f"/api/events/{event.id}",
        json={
            "code": event.code,
            "name": event.name,
            "venue": event.venue,
            "category": "concert",
            "starts_at": event.starts_at.isoformat(),
            "price": "20.00",
        },
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert set(response.json()) == {
        "id", "event_id", "user_id", "tickets", "total_price", "booked_at", "status"
    }
    assert response.json()["event_id"] == event.id
    assert response.json()["tickets"] == 2
    assert Decimal(str(response.json()["total_price"])) == Decimal("24.70")
    assert response.json()["status"] == "confirmed"
    assert updated_event.status_code == 200
    db_session.refresh(event)
    assert event.seats_available == 3


@pytest.mark.parametrize(
    "body",
    [
        {"tickets": 0},
        {"tickets": -1},
        {"tickets": 2.5},
        {"tickets": "2"},
        {"tickets": True},
        {"tickets": None},
        {},
    ],
    ids=["zero", "negative", "fraction", "string", "boolean", "null", "missing"],
)
def test_invalid_ticket_count_is_422_and_leaves_seats_unchanged(
    client, register_and_login, db_session, make_event, body
):
    event = make_event(seats_available=7)
    db_session.add(event)
    db_session.commit()

    response = client.post(
        f"/api/events/{event.id}/book",
        json=body,
        headers=register_and_login(),
    )

    db_session.refresh(event)
    assert response.status_code == 422
    assert event.seats_available == 7


def test_booking_more_than_available_is_conflict_without_seat_change(
    client, register_and_login, db_session, make_event
):
    event = make_event(seats_available=2)
    db_session.add(event)
    db_session.commit()

    response = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 3},
        headers=register_and_login(),
    )

    db_session.refresh(event)
    assert response.status_code == 409
    assert event.seats_available == 2


def test_booking_exactly_remaining_seats_sells_out_event(
    client, register_and_login, db_session, make_event
):
    event = make_event(seats_available=2)
    db_session.add(event)
    db_session.commit()

    response = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 2},
        headers=register_and_login(),
    )

    db_session.refresh(event)
    assert response.status_code == 201
    assert event.seats_available == 0


def test_started_event_cannot_be_booked_and_unknown_event_is_not_found(
    client, register_and_login, db_session, make_event
):
    headers = register_and_login()
    event = make_event(starts_at=datetime.now(timezone.utc) - timedelta(minutes=1))
    db_session.add(event)
    db_session.commit()

    started = client.post(
        f"/api/events/{event.id}/book", json={"tickets": 1}, headers=headers
    )
    missing = client.post(
        "/api/events/999999/book", json={"tickets": 1}, headers=headers
    )

    db_session.refresh(event)
    assert started.status_code == 409
    assert event.seats_available == 100
    assert missing.status_code == 404


def test_my_bookings_returns_only_callers_bookings_newest_first(
    client, register_and_login, db_session, make_user, make_event, make_booking
):
    first_headers = register_and_login(email="first@example.com")
    register_and_login(email="second@example.com")
    from app.models import User

    first_user = db_session.query(User).filter_by(email="first@example.com").one()
    second_user = db_session.query(User).filter_by(email="second@example.com").one()
    first_event = make_event(code="FIRST", name="First Event", venue="First Venue")
    second_event = make_event(code="SECOND", name="Second Event", venue="Second Venue")
    other_event = make_event(code="OTHER")
    older = make_booking(
        user=first_user,
        event=first_event,
        booked_at=datetime.now(timezone.utc) - timedelta(days=2),
    )
    newer = make_booking(
        user=first_user,
        event=second_event,
        booked_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    other = make_booking(user=second_user, event=other_event)
    db_session.add_all([first_event, second_event, other_event, older, newer, other])
    db_session.commit()

    response = client.get("/api/bookings/me", headers=first_headers)

    assert response.status_code == 200
    assert [booking["id"] for booking in response.json()] == [newer.id, older.id]
    assert other.id not in [booking["id"] for booking in response.json()]
    nested_event = response.json()[0]["event"]
    assert set(nested_event) == {
        "id", "code", "name", "venue", "starts_at"
    }
    assert nested_event["id"] == second_event.id
    assert nested_event["code"] == second_event.code
    assert nested_event["name"] == second_event.name
    assert nested_event["venue"] == second_event.venue
    assert datetime.fromisoformat(
        nested_event["starts_at"].replace("Z", "+00:00")
    ) == second_event.starts_at


def test_my_bookings_include_nested_event_after_it_has_started(
    client, register_and_login, db_session, make_user, make_event, make_booking
):
    headers = register_and_login(email="past-event-owner@example.com")
    from app.models import User

    user = db_session.query(User).filter_by(email="past-event-owner@example.com").one()
    event = make_event(
        code="PAST-EVENT",
        name="Past Event",
        venue="Old Venue",
        starts_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    booking = make_booking(user=user, event=event)
    db_session.add_all([event, booking])
    db_session.commit()

    response = client.get("/api/bookings/me", headers=headers)

    assert response.status_code == 200
    nested_event = response.json()[0]["event"]
    assert set(nested_event) == {"id", "code", "name", "venue", "starts_at"}
    assert nested_event["id"] == event.id
    assert nested_event["code"] == "PAST-EVENT"
    assert nested_event["name"] == "Past Event"
    assert nested_event["venue"] == "Old Venue"
    assert datetime.fromisoformat(
        nested_event["starts_at"].replace("Z", "+00:00")
    ) == event.starts_at


def test_cancel_checks_missing_owner_status_then_event_time_in_order(
    client, register_and_login, admin_headers, db_session, make_event
):
    owner_headers = register_and_login(email="owner@example.com")
    other_headers = register_and_login(email="other@example.com")
    event = make_event(seats_available=5)
    db_session.add(event)
    db_session.commit()
    created = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 2},
        headers=owner_headers,
    )
    booking_id = created.json()["id"]

    missing = client.post("/api/bookings/999999/cancel", headers=owner_headers)
    not_owner = client.post(
        f"/api/bookings/{booking_id}/cancel", headers=other_headers
    )
    admin_not_owner = client.post(
        f"/api/bookings/{booking_id}/cancel", headers=admin_headers
    )
    cancelled = client.post(
        f"/api/bookings/{booking_id}/cancel", headers=owner_headers
    )
    repeated = client.post(
        f"/api/bookings/{booking_id}/cancel", headers=owner_headers
    )
    db_session.refresh(event)
    seats_after_cancel = event.seats_available

    started_event = make_event(code="STARTED", seats_available=4)
    db_session.add(started_event)
    db_session.commit()
    started_booking = client.post(
        f"/api/events/{started_event.id}/book",
        json={"tickets": 1},
        headers=owner_headers,
    )
    from app.models import Event

    persisted_event = db_session.get(Event, started_event.id)
    persisted_event.starts_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()
    after_start = client.post(
        f"/api/bookings/{started_booking.json()['id']}/cancel",
        headers=owner_headers,
    )

    assert missing.status_code == 404
    assert not_owner.status_code == admin_not_owner.status_code == 403
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert repeated.status_code == 409
    assert seats_after_cancel == 5
    assert after_start.status_code == 409
    db_session.refresh(persisted_event)
    assert persisted_event.seats_available == 3