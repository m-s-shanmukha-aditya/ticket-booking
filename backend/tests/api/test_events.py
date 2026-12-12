from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from app.domain.enums import Category


def event_payload(**overrides):
    payload = {
        "code": "EVT-101",
        "name": "Future Concert",
        "venue": "Main Hall",
        "category": "concert",
        "starts_at": "2035-05-01T18:00:00+00:00",
        "price": "25.00",
        "seats_available": 20,
    }
    payload.update(overrides)
    return payload


def test_all_non_public_endpoints_require_a_token(client):
    requests = [
        ("GET", "/api/auth/me", None),
        ("POST", "/api/events", event_payload()),
        ("GET", "/api/events", None),
        ("GET", "/api/events/search", None),
        ("PUT", "/api/events/1", event_payload()),
        ("DELETE", "/api/events/1", None),
        ("POST", "/api/events/1/book", {"tickets": 1}),
        ("POST", "/api/events/1/add-seats", {"seats": 1}),
        ("GET", "/api/bookings/me", None),
        ("POST", "/api/bookings/1/cancel", None),
    ]

    for method, path, body in requests:
        response = client.request(method, path, json=body)
        assert response.status_code == 401, (method, path, response.text)


def test_normal_user_cannot_create_update_delete_or_add_seats(
    client, register_and_login, db_session, make_event
):
    headers = register_and_login()
    event = make_event()
    db_session.add(event)
    db_session.commit()

    responses = [
        client.post("/api/events", json=event_payload(), headers=headers),
        client.put(f"/api/events/{event.id}", json=event_payload(), headers=headers),
        client.delete(f"/api/events/{event.id}", headers=headers),
        client.post(
            f"/api/events/{event.id}/add-seats",
            json={"seats": 1},
            headers=headers,
        ),
    ]

    assert [response.status_code for response in responses] == [403, 403, 403, 403]
    assert all(set(response.json()) == {"detail"} for response in responses)


def test_admin_can_create_update_delete_and_add_seats(
    client, admin_headers
):
    created = client.post(
        "/api/events",
        json=event_payload(),
        headers=admin_headers,
    )
    assert created.status_code == 201
    event_id = created.json()["id"]

    updated = client.put(
        f"/api/events/{event_id}",
        json=event_payload(name="Updated Concert"),
        headers=admin_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Updated Concert"

    added = client.post(
        f"/api/events/{event_id}/add-seats",
        json={"seats": 3},
        headers=admin_headers,
    )
    assert added.status_code == 200
    assert added.json()["seats_available"] == 23

    deleted = client.delete(f"/api/events/{event_id}", headers=admin_headers)
    assert deleted.status_code == 204


def test_create_normalizes_code_and_allows_admin_to_create_past_event(
    client, admin_headers
):
    response = client.post(
        "/api/events",
        json=event_payload(
            code="  past-001  ",
            starts_at="2020-01-01T12:00:00+00:00",
        ),
        headers=admin_headers,
    )

    assert response.status_code == 201
    assert response.json()["code"] == "PAST-001"


def test_duplicate_code_is_rejected_on_create_and_update_but_own_code_is_allowed(
    client, admin_headers
):
    first = client.post(
        "/api/events", json=event_payload(code="  evt-201 "), headers=admin_headers
    )
    second = client.post(
        "/api/events", json=event_payload(code="EVT-202"), headers=admin_headers
    )
    duplicate_create = client.post(
        "/api/events", json=event_payload(code="eVt-201"), headers=admin_headers
    )
    duplicate_update = client.put(
        f"/api/events/{second.json()['id']}",
        json=event_payload(code=" EVT-201 "),
        headers=admin_headers,
    )
    own_code_update = client.put(
        f"/api/events/{second.json()['id']}",
        json=event_payload(code=" evt-202 ", name="Renamed"),
        headers=admin_headers,
    )

    assert first.status_code == second.status_code == 201
    assert duplicate_create.status_code == duplicate_update.status_code == 409
    assert own_code_update.status_code == 200
    assert own_code_update.json()["code"] == "EVT-202"
    assert set(duplicate_create.json()) == set(duplicate_update.json()) == {"detail"}


@pytest.mark.parametrize(
    "overrides",
    [
        {"category": "opera"},
        {"price": "-0.01"},
        {"seats_available": -1},
        {"starts_at": "2035-05-01T18:00:00"},
    ],
    ids=["invalid-category", "negative-price", "negative-seats", "naive-datetime"],
)
def test_create_rejects_invalid_event_fields(client, admin_headers, overrides):
    response = client.post(
        "/api/events",
        json=event_payload(**overrides),
        headers=admin_headers,
    )

    assert response.status_code == 422
    assert set(response.json()) == {"detail"}


def test_create_rejects_a_missing_required_field(client, admin_headers):
    payload = event_payload()
    del payload["name"]

    response = client.post("/api/events", json=payload, headers=admin_headers)

    assert response.status_code == 422


def test_update_cannot_change_seats(client, admin_headers):
    created = client.post("/api/events", json=event_payload(), headers=admin_headers)
    event_id = created.json()["id"]

    updated = client.put(
        f"/api/events/{event_id}",
        json=event_payload(name="Updated", seats_available=0),
        headers=admin_headers,
    )

    assert updated.status_code == 200
    assert updated.json()["seats_available"] == 20


@pytest.mark.parametrize(
    ("overrides", "missing_field"),
    [
        ({"category": "opera"}, None),
        ({"price": "-0.01"}, None),
        ({"starts_at": "2035-05-01T18:00:00"}, None),
        ({}, "name"),
    ],
    ids=["invalid-category", "negative-price", "naive-datetime", "missing-field"],
)
def test_update_rejects_invalid_fields(
    client, admin_headers, overrides, missing_field
):
    created = client.post("/api/events", json=event_payload(), headers=admin_headers)
    payload = event_payload()
    payload.pop("seats_available")
    payload.update(overrides)
    if missing_field:
        payload.pop(missing_field)

    response = client.put(
        f"/api/events/{created.json()['id']}",
        json=payload,
        headers=admin_headers,
    )

    assert response.status_code == 422
    assert set(response.json()) == {"detail"}


@pytest.mark.parametrize("method", ["put", "delete"])
def test_unknown_event_id_returns_not_found(client, admin_headers, method):
    if method == "put":
        response = client.put(
            "/api/events/999999",
            json=event_payload(),
            headers=admin_headers,
        )
    else:
        response = client.delete("/api/events/999999", headers=admin_headers)

    assert response.status_code == 404
    assert set(response.json()) == {"detail"}


def test_list_returns_only_upcoming_events_soonest_first(
    client, register_and_login, db_session, make_event
):
    headers = register_and_login()
    now = datetime.now(timezone.utc)
    later = make_event(code="LATER", starts_at=now + timedelta(days=2))
    past = make_event(code="PAST", starts_at=now - timedelta(days=2))
    sooner = make_event(code="SOONER", starts_at=now + timedelta(days=1))
    db_session.add_all([later, past, sooner])
    db_session.commit()

    response = client.get("/api/events", headers=headers)

    assert response.status_code == 200
    assert [event["code"] for event in response.json()] == ["SOONER", "LATER"]


def test_search_applies_each_filter_and_combines_them(
    client, register_and_login, db_session, make_event
):
    headers = register_and_login()
    target = make_event(
        code="TARGET",
        name="Cobalt Symphony",
        venue="North Hall",
        category=Category.CONCERT,
        starts_at=datetime(2030, 6, 15, 18, tzinfo=timezone.utc),
        price=Decimal("25.00"),
    )
    early = make_event(
        code="EARLY",
        name="Jazz Night",
        venue="South Arena",
        category=Category.SPORTS,
        starts_at=datetime(2028, 6, 15, 18, tzinfo=timezone.utc),
        price=Decimal("10.00"),
    )
    late = make_event(
        code="LATE",
        name="Jazz Night",
        venue="South Arena",
        category=Category.SPORTS,
        starts_at=datetime(2032, 6, 15, 18, tzinfo=timezone.utc),
        price=Decimal("90.00"),
    )
    db_session.add_all([target, early, late])
    db_session.commit()

    filters = [
        ({"name": "cObAlT"}, {target.id}),
        ({"venue": "nOrTh"}, {target.id}),
        ({"category": "concert"}, {target.id}),
        ({"date_from": "2030-06-01T00:00:00+00:00"}, {target.id, late.id}),
        ({"date_to": "2030-06-30T23:59:59+00:00"}, {target.id, early.id}),
        ({"price_min": "25"}, {target.id, late.id}),
        ({"price_max": "25"}, {target.id, early.id}),
        (
            {
                "name": "cobalt",
                "venue": "north",
                "category": "concert",
                "date_from": "2030-06-01T00:00:00+00:00",
                "date_to": "2030-06-30T23:59:59+00:00",
                "price_min": "25",
                "price_max": "25",
            },
            {target.id},
        ),
    ]
    for query, expected_ids in filters:
        response = client.get("/api/events/search", params=query, headers=headers)
        assert response.status_code == 200, (query, response.text)
        assert {event["id"] for event in response.json()} == expected_ids, (
            f"query failed: {query}"
        )

    no_match = client.get(
        "/api/events/search",
        params={"name": "no such event"},
        headers=headers,
    )
    assert no_match.status_code == 200
    assert no_match.json() == []


@pytest.mark.parametrize(
    "query",
    [
        {"price_min": "20", "price_max": "10"},
        {"date_from": "2031-02-01T00:00:00+00:00", "date_to": "2031-01-01T00:00:00+00:00"},
    ],
    ids=["min-price-after-max", "from-date-after-to-date"],
)
def test_search_rejects_reversed_filter_ranges(
    client, register_and_login, query
):
    response = client.get(
        "/api/events/search",
        params=query,
        headers=register_and_login(),
    )

    assert response.status_code == 422


@pytest.mark.parametrize("status", ["confirmed", "cancelled"])
def test_delete_rejects_events_with_any_booking(
    client, admin_headers, db_session, make_user, make_event, make_booking, status
):
    from app.domain.enums import BookingStatus

    user = make_user()
    event = make_event()
    booking = make_booking(
        user=user,
        event=event,
        status=BookingStatus(status),
    )
    db_session.add_all([user, event, booking])
    db_session.commit()

    response = client.delete(f"/api/events/{event.id}", headers=admin_headers)

    assert response.status_code == 409


def test_delete_without_bookings_returns_no_content_then_not_found(
    client, admin_headers
):
    created = client.post("/api/events", json=event_payload(), headers=admin_headers)
    event_id = created.json()["id"]

    deleted = client.delete(f"/api/events/{event_id}", headers=admin_headers)
    repeated = client.delete(f"/api/events/{event_id}", headers=admin_headers)

    assert deleted.status_code == 204
    assert repeated.status_code == 404


@pytest.mark.parametrize(
    "body",
    [{"seats": 0}, {"seats": -1}, {"seats": 1.5}, {}],
    ids=["zero", "negative", "non-integer", "missing"],
)
def test_add_seats_rejects_invalid_counts_without_mutating_event(
    client, admin_headers, db_session, make_event, body
):
    event = make_event(seats_available=8)
    db_session.add(event)
    db_session.commit()

    response = client.post(
        f"/api/events/{event.id}/add-seats",
        json=body,
        headers=admin_headers,
    )

    db_session.refresh(event)
    assert response.status_code == 422
    assert event.seats_available == 8


def test_add_seats_rejects_unknown_event(client, admin_headers):
    response = client.post(
        "/api/events/999999/add-seats",
        json={"seats": 1},
        headers=admin_headers,
    )

    assert response.status_code == 404