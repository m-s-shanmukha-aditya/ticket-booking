from functools import lru_cache
from typing import Generator

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import make_engine, make_session_factory
from app.domain.enums import Role
from app.domain.errors import InvalidToken
from app.models import User
from app.security import decode_access_token


bearer_scheme = HTTPBearer(auto_error=False)


@lru_cache
def _engine_for_url(database_url: str) -> Engine:
    return make_engine(database_url)


def get_db() -> Generator[Session, None, None]:
    settings = get_settings()
    session = make_session_factory(_engine_for_url(settings.database_url))()
    try:
        yield session
    finally:
        session.close()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: Session = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    settings = get_settings()
    try:
        user_id = decode_access_token(credentials.credentials, settings.jwt_secret)
    except InvalidToken as error:
        raise HTTPException(
            status_code=401,
            detail="invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role is not Role.ADMIN:
        from app.domain.errors import AdminRequired

        raise AdminRequired("administrator access is required")
    return user