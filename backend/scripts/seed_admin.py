from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.config import get_settings
from app.database import make_engine, make_session_factory
from app.services.auth_service import AuthService


class SeedAdminSettings(BaseSettings):
    name: str | None = Field(default=None, validation_alias="ADMIN_NAME")
    email: str | None = Field(default=None, validation_alias="ADMIN_EMAIL")
    password: str | None = Field(default=None, validation_alias="ADMIN_PASSWORD")

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


def main() -> int:
    seed_settings = SeedAdminSettings()
    missing = [
        name
        for name, value in (
            ("ADMIN_NAME", seed_settings.name),
            ("ADMIN_EMAIL", seed_settings.email),
            ("ADMIN_PASSWORD", seed_settings.password),
        )
        if not value
    ]
    if missing:
        print(f"Missing required environment variable(s): {', '.join(missing)}")
        return 1

    settings = get_settings()
    engine = make_engine(settings.database_url)
    session = make_session_factory(engine)()
    try:
        admin = AuthService(
            session,
            settings.jwt_secret,
            settings.jwt_expire_minutes,
        ).create_admin(
            name=seed_settings.name,
            email=seed_settings.email,
            password=seed_settings.password,
        )
        print(f"Admin ready: {admin.email} (id={admin.id})")
    finally:
        session.close()
        engine.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())