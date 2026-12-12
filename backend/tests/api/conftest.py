from collections.abc import Callable, Generator

import pytest


@pytest.fixture
def app(db_session, engine):
    from app.database import make_session_factory
    from app.dependencies import get_db
    from app.main import create_app

    application = create_app()
    session_factory = make_session_factory(engine)

    def override_get_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    application.dependency_overrides[get_db] = override_get_db
    return application


@pytest.fixture
def client(app) -> Generator[object, None, None]:
    from fastapi.testclient import TestClient

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def register_and_login(client) -> Callable[..., dict[str, str]]:
    def helper(
        *,
        name: str = "Alice",
        email: str = "alice@example.com",
        password: str = "correct-horse-battery",
    ) -> dict[str, str]:
        registration = client.post(
            "/api/auth/register",
            json={"name": name, "email": email, "password": password},
        )
        assert registration.status_code == 201
        login = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert login.status_code == 200
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    return helper


@pytest.fixture
def create_admin(db_session) -> Callable[..., object]:
    def helper(
        *,
        name: str = "Admin",
        email: str = "admin@example.com",
        password: str = "admin-password-123",
    ) -> object:
        from app.config import get_settings
        from app.services.auth_service import AuthService

        settings = get_settings()
        service = AuthService(
            db_session,
            settings.jwt_secret,
            settings.jwt_expire_minutes,
        )
        return service.create_admin(name=name, email=email, password=password)

    return helper


@pytest.fixture
def admin_headers(client, create_admin) -> dict[str, str]:
    admin = create_admin()
    login = client.post(
        "/api/auth/login",
        json={"email": admin.email, "password": "admin-password-123"},
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}