import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import (
    email_already_registered,
    invalid_credentials,
    invalid_token,
)
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.db.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import AccessTokenResponse, UserRegister


class AuthService:
    def __init__(
        self,
        session: AsyncSession,
        users: UserRepository,
        settings: Settings,
    ) -> None:
        self._session = session
        self._users = users
        self._settings = settings

    async def register(self, data: UserRegister) -> User:
        email = str(data.email)
        if await self._users.get_by_email(email) is not None:
            raise email_already_registered()

        user = User(email=email, password_hash=hash_password(data.password))
        self._users.add(user)
        try:
            await self._session.commit()
        except IntegrityError as exc:
            await self._session.rollback()
            raise email_already_registered() from exc

        await self._session.refresh(user)
        return user

    async def login(self, email: str, password: str) -> AccessTokenResponse:
        user = await self._users.get_by_email(email)
        encoded_hash = user.password_hash if user is not None else DUMMY_PASSWORD_HASH
        if not verify_password(password, encoded_hash) or user is None:
            raise invalid_credentials()

        return AccessTokenResponse(
            access_token=create_access_token(user.id, self._settings),
            expires_in=self._settings.access_token_expire_minutes * 60,
        )

    async def get_user_from_token(self, token: str) -> User:
        user_id: uuid.UUID = decode_access_token(token, self._settings)
        user = await self._users.get_by_id(user_id)
        if user is None:
            raise invalid_token()
        return user
