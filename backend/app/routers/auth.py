from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.dependencies import get_current_user, get_db
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.services.auth_service import AuthService


router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, session: Session = Depends(get_db)) -> User:
    settings = get_settings()
    return AuthService(session, settings.jwt_secret, settings.jwt_expire_minutes).register(
        name=payload.name,
        email=str(payload.email),
        password=payload.password,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, session: Session = Depends(get_db)) -> dict[str, str]:
    settings = get_settings()
    return AuthService(session, settings.jwt_secret, settings.jwt_expire_minutes).login(
        email=str(payload.email),
        password=payload.password,
    )


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)) -> User:
    return user