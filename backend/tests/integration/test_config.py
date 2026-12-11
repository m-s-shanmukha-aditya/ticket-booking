from app.config import get_settings


def test_settings_load_non_empty_database_urls_and_integer_expiry():
    settings = get_settings()

    assert settings.database_url
    assert settings.test_database_url
    assert isinstance(settings.jwt_expire_minutes, int)


def test_get_settings_returns_the_cached_settings():
    assert get_settings() is get_settings()
