from pydantic import EmailStr, Field, field_validator

from app.domain.enums import Role
from app.schemas.common import ORMModel


class RegisterRequest(ORMModel):
    name: str = Field(max_length=255)
    email: EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:
        password_bytes = value.encode("utf-8")
        if len(password_bytes) < 8:
            raise ValueError("password must be at least 8 bytes")
        if len(password_bytes) > 72:
            raise ValueError("password must not exceed 72 bytes")
        return value


class LoginRequest(ORMModel):
    email: EmailStr
    password: str


class UserResponse(ORMModel):
    id: int
    name: str
    email: str
    role: Role


class TokenResponse(ORMModel):
    access_token: str
    token_type: str = "bearer"