from collections.abc import Callable, Generator
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.engine.url import make_url
from sqlalchemy.orm import Session


@pytest.fixture(scope="session")
def engine() -> Generator[Engine, None, None]:
    import app.models  # noqa: F401  (registers every table on Base.metadata)
    from app.config import get_settings
    from app.database import Base, make_engine

    settings = get_settings()
    database_name = make_url(settings.test_database_url).database or ""
    if not database_name.endswith("_test"):
        pytest.exit(
            f"Refusing to run: test database '{database_name}' must end with '_test'",
            returncode=2,
        )

    database_engine = make_engine(settings.test_database_url)
    Base.metadata.drop_all(database_engine)  # clear leftovers from a crashed run
    Base.metadata.create_all(database_engine)
    try:
        yield database_engine
    finally:
        Base.metadata.drop_all(database_engine)
        database_engine.dispose()


@pytest.fixture
def db_session(engine: Engine) -> Generator[Session, None, None]:
    from app.database import make_session_factory
    from app.database import Base

    session = make_session_factory(engine)()
    try:
        yield session
    finally:
        session.rollback()
        session.execute(
            text(
                "TRUNCATE TABLE "
                + ", ".join(f'"{table.name}"' for table in reversed(Base.metadata.sorted_tables))
                + " RESTART IDENTITY CASCADE"
            )
        )
        session.commit()
        session.close()


@pytest.fixture
def make_user() -> Callable[..., object]:
    from app.domain.enums import Role
    from app.models import User

    def factory(
        *,
        name: str = "Alice",
        email: str = "alice@example.com",
        password_hash: str = "hashed-password",
        role: Role = Role.USER,
    ) -> User:
        return User(
            name=name,
            email=email,
            password_hash=password_hash,
            role=role,
        )

    return factory


@pytest.fixture
def make_event() -> Callable[..., object]:
    from app.domain.enums import Category
    from app.models import Event

    def factory(
        *,
        code: str = "EVT-001",
        name: str = "Test Concert",
        venue: str = "Main Hall",
        category: Category = Category.CONCERT,
        starts_at: datetime | None = None,
        price: Decimal = Decimal("10.50"),
        seats_available: int = 100,
    ) -> Event:
        return Event(
            code=code,
            name=name,
            venue=venue,
            category=category,
            starts_at=starts_at or datetime(2030, 1, 1, 18, 0, tzinfo=timezone.utc),
            price=price,
            seats_available=seats_available,
        )

    return factory


@pytest.fixture
def make_booking() -> Callable[..., object]:
    from app.domain.enums import BookingStatus
    from app.models import Booking

    def factory(
        *,
        user: object,
        event: object,
        tickets: int = 2,
        total_price: Decimal | None = None,
        booked_at: datetime | None = None,
        status: BookingStatus = BookingStatus.CONFIRMED,
    ) -> Booking:
        return Booking(
            user=user,
            event=event,
            tickets=tickets,
            total_price=total_price if total_price is not None else event.price * tickets,
            booked_at=booked_at or datetime.now(timezone.utc) - timedelta(minutes=1),
            status=status,
        )

    return factory
