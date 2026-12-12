# Event Ticket Booking System: Specification

## Stack
- Backend: Python, FastAPI, SQLAlchemy 2.x, Pydantic v2, PostgreSQL, JWT (PyJWT), bcrypt
- Frontend: React, Vite, Tailwind CSS
- Tests: pytest + pytest-cov against a real PostgreSQL test database (no in-memory DB)
- Layers: routers (HTTP) -> services (business rules) -> repositories (DB access); pure rule functions live in `domain/`

## Roles and auth
- Roles: `user` and `admin`. Registration always creates `user` and ignores any `role` in the request body. Admins are created only by a seed script.
- Register needs name (trimmed, not blank), email (valid address, unique, trimmed and stored lowercase) and password (8 to 72 bytes). Login takes JSON `{email, password}` and returns `{access_token, token_type}` with type `bearer`.
- JWT: HS256, 60 minute expiry, `sub` = user id. The role is always read from the database, never trusted from the token.
- Every endpoint except register and login requires a valid token (401 otherwise). Admin-only endpoints return 403 for normal users.
- Auth failures return 401 with a `WWW-Authenticate: Bearer` header. A wrong password and an unknown email return the same 401 body.

## Entities
- User: id, name, email, password_hash, role
- Event: id, code (unique, trimmed, stored uppercase), name, venue, category (concert | conference | sports | theatre), starts_at (timezone-aware, stored UTC), price (decimal, >= 0), seats_available (int, >= 0)
- Booking: id, user_id, event_id, tickets (>= 1), total_price (price at booking time x tickets), booked_at, status (confirmed | cancelled)

## Endpoints
| Method | Path | Access | Success |
|---|---|---|---|
| POST | /api/auth/register | public | 201, returns `{id, name, email, role}` |
| POST | /api/auth/login | public | 200 |
| GET | /api/auth/me | logged in | 200, returns `{id, name, email, role}` |
| POST | /api/events | admin | 201 |
| GET | /api/events | logged in | 200, upcoming events only (starts_at > now), soonest first |
| GET | /api/events/search | logged in | 200, upcoming events matching all given filters |
| PUT | /api/events/{id} | admin | 200 |
| DELETE | /api/events/{id} | admin | 204 |
| POST | /api/events/{id}/book | logged in | 201, body `{"tickets": n}`, returns the booking |
| POST | /api/events/{id}/add-seats | admin | 200, body `{"seats": n}`, returns the event |
| GET | /api/bookings/me | logged in | 200, returns each booking with a nested event summary `{id, code, name, venue, starts_at}` |
| POST | /api/bookings/{id}/cancel | owner only | 200, returns the booking |

Search filters (all optional, combined with AND): `name` and `venue` (partial, case-insensitive), `category` (exact), `date_from`, `date_to`, `price_min`, `price_max`. `price_min > price_max` or `date_from > date_to` returns 422. `/events/search` is registered before `/events/{id}`.

A booking is returned as `{id, event_id, user_id, tickets, total_price, booked_at, status}`. GET /api/bookings/me additionally includes a nested event summary `{id, code, name, venue, starts_at}` on each booking; book and cancel responses don't.

## Business rules
1. Event code is unique. Creating or updating an event to a code already used by another event is rejected with 409 and a clear message. Updating an event while keeping its own code is allowed.
2. Tickets must be a whole number >= 1 (else 422) and <= seats available (else 409). On any rejection, seats_available does not change.
3. Booking an event whose starts_at has passed or equals now is rejected with 409.
4. A successful booking stores user, event, tickets, total_price (snapshot of the price at booking time), booked_at and status `confirmed`, and reduces seats_available by the ticket count.
5. Cancellation checks run in this order: booking exists (else 404), caller is the owner (else 403, even for admins), status is `confirmed` (else 409), event has not started (else 409). It sets status `cancelled` and returns the tickets to seats_available.
6. add-seats: seats must be a whole number >= 1 (else 422). It increases seats_available by that amount. Unknown event is 404.

## Decisions on points the kata leaves open
- Status codes: 201 created, 204 deleted, 401 unauthenticated, 403 forbidden, 404 not found, 409 business rule conflict, 422 malformed input.
- Services normalise input: emails are trimmed and lowercased, names are trimmed, event codes are trimmed and uppercased. Models and repositories store what they are given.
- PUT updates code, name, venue, category, starts_at and price. It does not change seats (use add-seats). Price changes never affect existing bookings.
- Datetimes are ISO 8601 and must include a timezone; naive datetimes are rejected with 422. They are stored and compared in UTC.
- Admins may create events with any date. Past events are excluded from listing and search and cannot be booked.
- Deleting an event that has any booking, including cancelled ones, is rejected with 409. Without bookings it returns 204.
- Booking and cancelling run in one DB transaction with a row lock on the event (`SELECT ... FOR UPDATE`) so seats can never oversell or go negative. Cancel re-reads the booking status after taking the lock.
- Passwords are limited to 72 bytes because bcrypt ignores the rest.
- The admin seed creates an admin from `ADMIN_NAME`, `ADMIN_EMAIL` and `ADMIN_PASSWORD`. Running it twice creates one user. If a normal user already has that email, they are promoted and their password is not changed.
- Services take an injectable `now` so time-based rules can be tested.

## Out of scope
Payments, email, password reset, refresh tokens, pagination.