from datetime import datetime, timedelta, timezone

import jwt
import pytest


def test_register_returns_normalized_public_user_and_ignores_requested_role(client):
    response = client.post(
        "/api/auth/register",
        json={
            "name": "  Alice Example  ",
            "email": "  Alice@Example.COM  ",
            "password": "correct-horse-battery",
            "role": "admin",
        },
    )

    assert response.status_code == 201
    assert response.json() == {
        "id": response.json()["id"],
        "name": "Alice Example",
        "email": "alice@example.com",
        "role": "user",
    }
    assert set(response.json()) == {"id", "name", "email", "role"}


def test_register_rejects_duplicate_email_case_insensitively(client):
    first = client.post(
        "/api/auth/register",
        json={"name": "Alice", "email": "alice@example.com", "password": "long-password"},
    )
    duplicate = client.post(
        "/api/auth/register",
        json={"name": "Another", "email": "ALICE@EXAMPLE.COM", "password": "long-password"},
    )

    assert first.status_code == 201
    assert duplicate.status_code == 409


@pytest.mark.parametrize(
    ("name", "email", "password"),
    [
        ("Alice", "not-an-email", "long-password"),
        ("Alice", "alice@example.com", "short7"),
        ("Alice", "alice@example.com", "p" * 73),
        ("Alice", "alice@example.com", "é" * 37),
        ("   ", "alice@example.com", "long-password"),
    ],
    ids=["invalid-email", "short-password", "long-ascii-password", "over-72-password-bytes", "blank-name"],
)
def test_register_rejects_invalid_fields(client, name, email, password):
    response = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": password},
    )

    assert response.status_code == 422


def test_login_is_case_insensitive_and_token_subject_is_user_id(
    client, register_and_login, db_session
):
    headers = register_and_login(email="alice@example.com")
    response = client.post(
        "/api/auth/login",
        json={"email": "ALICE@EXAMPLE.COM", "password": "correct-horse-battery"},
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    from app.config import get_settings

    claims = jwt.decode(
        response.json()["access_token"],
        get_settings().jwt_secret,
        algorithms=["HS256"],
    )
    from app.models import User

    user = db_session.query(User).filter_by(email="alice@example.com").one()
    assert int(claims["sub"]) == user.id
    assert headers["Authorization"].startswith("Bearer ")


def test_wrong_password_and_unknown_email_have_identical_401_responses(
    client, register_and_login
):
    register_and_login()
    wrong_password = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "wrong-password"},
    )
    unknown_email = client.post(
        "/api/auth/login",
        json={"email": "missing@example.com", "password": "wrong-password"},
    )

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()
    assert set(wrong_password.json()) == {"detail"}
    assert wrong_password.headers["www-authenticate"] == "Bearer"


def test_me_returns_only_the_public_user_profile(client, register_and_login):
    headers = register_and_login(name="Alice Example")

    response = client.get("/api/auth/me", headers=headers)

    assert response.status_code == 200
    assert set(response.json()) == {"id", "name", "email", "role"}
    assert response.json()["name"] == "Alice Example"
    assert response.json()["email"] == "alice@example.com"
    assert response.json()["role"] == "user"


@pytest.mark.parametrize(
    "authorization",
    [None, "Basic abc", "Bearer garbage"],
    ids=["missing", "wrong-scheme", "garbage-token"],
)
def test_me_rejects_missing_or_invalid_authorization(client, authorization):
    headers = {} if authorization is None else {"Authorization": authorization}

    response = client.get("/api/auth/me", headers=headers)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_me_rejects_expired_token(client, register_and_login, db_session):
    register_and_login()
    from app.config import get_settings
    from app.models import User

    user = db_session.query(User).filter_by(email="alice@example.com").one()

    expired = jwt.encode(
        {
            "sub": str(user.id),
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        get_settings().jwt_secret,
        algorithm="HS256",
    )

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {expired}"},
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.headers["www-authenticate"] == "Bearer"


def test_me_rejects_token_for_deleted_user(client, register_and_login, db_session):
    headers = register_and_login()
    from app.models import User

    user = db_session.query(User).filter_by(email="alice@example.com").one()
    db_session.delete(user)
    db_session.commit()

    response = client.get("/api/auth/me", headers=headers)

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_existing_token_reads_promoted_role_from_database(
    client, register_and_login, db_session
):
    headers = register_and_login()
    from app.domain.enums import Role
    from app.models import User

    user = db_session.query(User).filter_by(email="alice@example.com").one()
    user.role = Role.ADMIN
    db_session.commit()

    response = client.get("/api/auth/me", headers=headers)

    assert response.status_code == 200
    assert response.json()["role"] == "admin"


def test_admin_claim_cannot_elevate_a_normal_user(
    client, register_and_login, db_session
):
    headers = register_and_login()
    from app.config import get_settings
    from app.models import User

    user = db_session.query(User).filter_by(email="alice@example.com").one()

    forged_role_token = jwt.encode(
        {
            "sub": str(user.id),
            "role": "admin",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        get_settings().jwt_secret,
        algorithm="HS256",
    )

    response = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {forged_role_token}"},
    )

    assert response.status_code == 200
    assert response.json()["role"] == "user"
    assert headers["Authorization"].startswith("Bearer ")