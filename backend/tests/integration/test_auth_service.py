import bcrypt
from sqlalchemy import func, select


def _create_admin_service(session):
    from app.config import get_settings
    from app.services.auth_service import AuthService

    settings = get_settings()
    return AuthService(session, settings.jwt_secret, settings.jwt_expire_minutes)


def test_create_admin_is_idempotent_and_stores_a_hashed_password(db_session):
    service = _create_admin_service(db_session)
    first = service.create_admin(
        name="Admin",
        email="admin@example.com",
        password="admin-password-123",
    )
    second = service.create_admin(
        name="Admin",
        email="admin@example.com",
        password="admin-password-123",
    )
    from app.models import User

    count = db_session.scalar(select(func.count()).select_from(User))

    assert first.id == second.id
    assert first.role.value == "admin"
    assert first.password_hash != "admin-password-123"
    assert bcrypt.checkpw(
        b"admin-password-123",
        first.password_hash.encode("utf-8"),
    )
    assert count == 1


def test_create_admin_promotes_existing_user_without_changing_password(
    db_session, make_user
):
    from app.domain.enums import Role

    normal_user = make_user(
        email="promote@example.com",
        password_hash="original-password-hash",
        role=Role.USER,
    )
    db_session.add(normal_user)
    db_session.commit()
    user_id = normal_user.id

    promoted = _create_admin_service(db_session).create_admin(
        name="Promoted Admin",
        email="PROMOTE@example.com",
        password="new-admin-password",
    )

    db_session.refresh(normal_user)
    assert promoted.id == user_id
    assert normal_user.role is Role.ADMIN
    assert normal_user.password_hash == "original-password-hash"