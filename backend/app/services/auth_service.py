from sqlalchemy.orm import Session

from app.domain.enums import Role
from app.domain.errors import InvalidCredentials, InvalidInput
from app.models import User
from app.repositories.user_repository import UserRepository
from app.security import create_access_token, hash_password, verify_password


class AuthService:
    def __init__(
        self,
        session: Session,
        jwt_secret: str,
        jwt_expire_minutes: int,
    ) -> None:
        self._session = session
        self._users = UserRepository(session)
        self._jwt_secret = jwt_secret
        self._jwt_expire_minutes = jwt_expire_minutes

    @staticmethod
    def _normalized_name(name: str) -> str:
        normalized = name.strip()
        if not normalized:
            raise InvalidInput("name must not be blank")
        return normalized

    @staticmethod
    def _normalized_email(email: str) -> str:
        normalized = email.strip().lower()
        if not normalized:
            raise InvalidInput("email must not be blank")
        return normalized

    @staticmethod
    def _validate_password(password: str) -> None:
        size = len(password.encode("utf-8"))
        if size < 8 or size > 72:
            raise InvalidInput("password must be between 8 and 72 UTF-8 bytes")

    def register(self, *, name: str, email: str, password: str) -> User:
        try:
            self._validate_password(password)
            user = User(
                name=self._normalized_name(name),
                email=self._normalized_email(email),
                password_hash=hash_password(password),
                role=Role.USER,
            )
            self._users.add(user)
            self._session.commit()
            return user
        except Exception:
            self._session.rollback()
            raise

    def login(self, *, email: str, password: str) -> dict[str, str]:
        try:
            user = self._users.get_by_email(self._normalized_email(email))
            if user is None or not verify_password(password, user.password_hash):
                raise InvalidCredentials("email or password is incorrect")
            token = create_access_token(
                user.id,
                self._jwt_secret,
                self._jwt_expire_minutes,
            )
            return {"access_token": token, "token_type": "bearer"}
        except Exception:
            self._session.rollback()
            raise

    def get_user(self, user_id: int) -> User | None:
        return self._users.get_by_id(user_id)

    def create_admin(self, *, name: str, email: str, password: str) -> User:
        try:
            normalized_email = self._normalized_email(email)
            user = self._users.get_by_email(normalized_email)
            if user is None:
                self._validate_password(password)
                user = User(
                    name=self._normalized_name(name),
                    email=normalized_email,
                    password_hash=hash_password(password),
                    role=Role.ADMIN,
                )
                self._users.add(user)
            else:
                user.role = Role.ADMIN
            self._session.commit()
            return user
        except Exception:
            self._session.rollback()
            raise