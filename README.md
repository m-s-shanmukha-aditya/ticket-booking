# Event Ticket Booking System

A full-stack event ticket booking app, built test-first as a take-home assessment (TDD kata). Users register, browse and search upcoming events, book tickets and cancel bookings. Admins manage events and seats.

**API docs (local):** http://127.0.0.1:8000/docs

![Events page](docs/images/03-events.png)

## Features

- Registration and login with JWT authentication; roles `user` and `admin`
- Upcoming events list with search and filters (name, venue, category, date range, price range)
- Book tickets (choose the number of tickets), with the total price calculated on the server
- My Bookings page with cancellation (owner only, before the event starts)
- Admin tools: create, edit and delete events, and add seats
- Responsive UI with animation that respects the reduced-motion setting

## Screenshots

| Login | Events and search |
|---|---|
| ![Login](docs/images/01-login.png) | ![Search](docs/images/04-events-search.png) |

| Booking dialog | My bookings |
|---|---|
| ![Booking](docs/images/05-booking-dialog.png) | ![My bookings](docs/images/07-my-bookings.png) |

| Admin | Mobile |
|---|---|
| ![Admin](docs/images/08-admin.png) | ![Mobile](docs/images/10-mobile.png) |

## Tech stack

- **Backend:** Python, FastAPI, SQLAlchemy 2.x, Pydantic v2, PostgreSQL 16, PyJWT, bcrypt
- **Frontend:** React, Vite, Tailwind CSS, motion
- **Tests:** pytest and pytest-cov against a real PostgreSQL test database; Vitest for the frontend helpers
- **Tooling:** Docker Compose (database), Git

## Architecture

```
routers (HTTP only)  ->  services (business rules, own the transaction)  ->  repositories (DB access, never commit)
                                   |
                           app/domain (pure rule functions, no DB or HTTP)
```

- Pure rules (ticket count, pricing, event timing, cancellation order) live in `backend/app/domain/` and are unit tested without a database.
- Services own the transaction. Booking and cancelling lock the event row with `SELECT ... FOR UPDATE`, so seats can never oversell or go negative.
- The database also enforces integrity (CHECK constraints, unique indexes, `ON DELETE RESTRICT` foreign keys).

```
backend/    FastAPI app, scripts, tests
frontend/   React app
docker/     database init script
docs/       screenshots
prompts/    AI chat history, grouped as backend/, frontend/ and planning/
SPEC.md     specification written before the code
```

## Getting started

### Prerequisites

Python 3.11+, Node.js (LTS), Docker Desktop, Git.

### 1. Configure

Copy `.env.example` to `.env` in the repository root and fill in the values. The password inside `DATABASE_URL` and `TEST_DATABASE_URL` must match `POSTGRES_PASSWORD`. Use letters and digits only in that password. Generate a secret with `python -c "import secrets; print(secrets.token_hex(32))"`.

### 2. Start the database

```bash
docker compose up -d
docker compose ps   # wait until the status is "healthy"
```

This creates the `ticketing` database (from `POSTGRES_USER`) and the `ticketing_test` database used by the tests.

### 3. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m scripts.init_db       # creates the tables (no migrations in this project)
python -m scripts.seed_admin    # creates the admin from ADMIN_* in .env
uvicorn app.main:app --reload
```

The API runs at http://127.0.0.1:8000 and the interactive docs at `/docs`.

### 4. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (usually http://localhost:5173). The dev server proxies `/api` to the backend, so no CORS setup is needed.

### 5. Run the tests

```bash
cd backend
python -m pytest                 # needs the database container running
python -m pytest --cov=app --cov-report=term

cd ../frontend
npm test
```

## API overview

| Method | Path | Access |
|---|---|---|
| POST | /api/auth/register | public |
| POST | /api/auth/login | public |
| GET | /api/auth/me | logged in |
| POST | /api/events | admin |
| GET | /api/events | logged in (upcoming only) |
| GET | /api/events/search | logged in |
| PUT / DELETE | /api/events/{id} | admin |
| POST | /api/events/{id}/book | logged in |
| POST | /api/events/{id}/add-seats | admin |
| GET | /api/bookings/me | logged in (each booking includes a nested event summary) |
| POST | /api/bookings/{id}/cancel | booking owner |

Errors are always `{"detail": "..."}` with these codes: 401 unauthenticated, 403 forbidden, 404 not found, 409 business-rule conflict, 422 malformed input. The full specification, including every rule and decision, is in [SPEC.md](SPEC.md).

## Key design decisions

- **Spec first.** `SPEC.md` was written before any code and records the choices the kata left open (status codes, normalisation, delete rules, cancel check order).
- **Role is never in the token.** It is read from the database on every request, so a role change takes effect immediately.
- **JWT algorithm pinned to HS256** on decode, which rejects `alg: none` and other algorithms.
- **Passwords limited to 72 bytes** because bcrypt ignores the rest.
- **Money is `Decimal` / `Numeric(10,2)`**, and a booking stores a price snapshot, so later price changes never alter old bookings.
- **Strict integers** for ticket and seat counts (booleans, floats and strings are rejected).
- **Deleting an event with any booking is rejected (409)**, including cancelled bookings, to keep history intact.

## Test-driven development

The git history follows red, then green: a `test:` commit with failing tests, followed by the `feat:` commit that makes them pass. The order of work was domain rules, security helpers, persistence, then the API and concurrency tests, then the frontend helpers. The optional refactor step was done only where time allowed.

Concurrency is tested with real threads and a separate session per thread: 10 simultaneous one-ticket bookings on 5 seats end with exactly 5 confirmed bookings and 0 seats left, and two simultaneous cancels of one booking restore the seats once.

## Test report

Full output: [test-report.txt](test-report.txt)

**Backend: 151 tests passed, 97% coverage** (718 statements in `app/`, 23 not covered). All tests run against a real PostgreSQL test database.

| Area | Tests |
|---|---|
| Unit: ticket rules, pricing, event timing, cancellation, password and JWT helpers | 58 |
| Integration: models and constraints, user repository, settings, admin seed service, concurrency | 33 |
| API: auth, events, bookings | 60 |

Coverage is 100% for the domain rules, models, routers and error handling. The lowest modules are `dependencies.py` (85%), `event_repository.py` (91%) and `auth_service.py` (91%). The test run prints warnings that come from short secrets used in the JWT tests and a deprecation notice in the test client. Neither affects the application.

**Frontend:** the pure helpers (price and date formatting, booking and cancel rules, API error parsing) have Vitest tests, run with `npm test`.

## How I built this, and how I used AI

I treated AI as a pair-programming partner and kept the decisions and the process in my own hands. I used two tools, in different roles.

**Claude (claude.ai chat): planning and prompt design**

Before writing any code, I discussed the assignment with Claude to decide what to build and in what order. From those discussions came the stage plan, the specification, and the prompts I gave to Copilot for each stage:

| Stage | What was decided | What Claude helped with | What Copilot did |
|---|---|---|---|
| Setup | Real PostgreSQL in Docker, separate dev and test databases, pytest config | Suggested the structure; I created, ran and debugged it by hand | Nothing |
| Specification | Rules, status codes, cancel check order, delete rules | Drafted `SPEC.md`; I reviewed it and added the `/api/auth/me` and bookings-summary lines myself | Nothing |
| Domain rules | Function names, signatures and error types | Wrote the red and green prompts | Wrote the failing tests, then the code |
| Security and persistence | bcrypt, HS256 pinned, role read from the database, constraints in the database | Wrote the prompts and reviewed the tests for gaps | Tests, then models, repository and helpers |
| API and concurrency | Layering, row locking, error mapping, seed script | Wrote the prompts; rewrote some of the model, `conftest.py` and repository tests | Tests, then routers, services and schemas |
| Frontend | Screens, flows, design constraints | Wrote the prompt (test-first helpers, then design and motion) | Built the React app |

**GitHub Copilot in VS Code (Local agent): implementation**

Copilot wrote the failing tests (red) and then the minimum code to pass them (green) for each stage, following the prompts and interfaces I gave it. The model shown in the panel was GPT 6 Luna for most sessions. One task was auto-routed to MAI Code 2 Flash before I switched.

**My process**

- I kept the red and green phases separate: failing tests were committed before the implementation intended to make them pass.
- I ran the backend tests myself after the main implementation sessions, investigated failures, exercised the API through `/docs`, and manually checked the primary user flows in the browser.
- I reviewed generated code and test results before deciding whether to proceed to the next stage.
- Commits containing AI-assisted contributions carry a `Co-authored-by` trailer.
- Every session used for the implementation is exported unedited in `prompts/`, grouped into `backend/`, `frontend/` and `planning/` (the Claude planning conversation). The bookings API change shares a log with the frontend session because the issue was discovered during that session.

**Where I made the calls or corrected the AI**

- **Development direction:** I decided what to build and in what order. I used Claude to plan the stages and prepare prompts, then directed Copilot to work on one stage at a time.
- **Environment setup:** I configured the development environment by hand, including fixing the Docker initialization script, `.env` loading and Python environment.
- **Model responsibilities:** Copilot generated tests that placed normalisation logic in the models. I rejected those tests because normalisation belonged in the service layer, and the proposed model tests would have obscured the case-insensitive email constraint.
- **Specification versus test data:** A generated search test contradicted the specification's AND semantics. Copilot raised the inconsistency; I checked it against the specification, identified the test data as incorrect and had it corrected rather than changing the application behaviour.
- **API contract:** While building the bookings page, I identified that past events could not display their names. I changed the API contract to return a nested event summary and made the change test-first before continuing.
- **Application startup:** I added the `app = create_app()` line required by Uvicorn, which the tests did not require.

**Honest notes**

- The first attempt at the API tests failed because of missing fixtures. I discarded that attempt and started again.
- One commit message was pushed with an unfilled template placeholder from an AI-generated suggestion. I noticed the issue afterward and corrected the commit message. This made me more careful about reviewing generated Git commands and commit metadata rather than treating suggestions as ready to execute.
- Some earlier commit messages are shorter and less descriptive than I would write today.
- The optional refactor step (a shared positive-integer helper) was skipped because of time constraints.

## Reflection

AI helped me finish the repetitive parts of the project faster, especially writing tests, boilerplate code and connecting different layers. But it didn't always get things right. Some generated tests went against the specification, and some implementation suggestions didn't fit the design I wanted.

I had to review the output, question suggestions and make changes when needed. Writing the specification first and following a test-first approach helped me keep the implementation on track.

If I were to do this again, I would spend more time reviewing the generated code before committing and leave enough time for refactoring.

## Known limitations

No migrations (tables come from `create_all`), no pagination, no refresh tokens, the token is stored in `localStorage`, and there is no CI pipeline yet.