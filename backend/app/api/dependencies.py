from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import authentication_required
from app.db.models.user import User
from app.db.session import get_db_session
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService

bearer_scheme = HTTPBearer(auto_error=False)

DatabaseSession = Annotated[AsyncSession, Depends(get_db_session)]
AppSettings = Annotated[Settings, Depends(get_settings)]
BearerCredentials = Annotated[
    HTTPAuthorizationCredentials | None,
    Depends(bearer_scheme),
]


def get_auth_service(session: DatabaseSession, settings: AppSettings) -> AuthService:
    return AuthService(session, UserRepository(session), settings)


AuthServiceDependency = Annotated[AuthService, Depends(get_auth_service)]


async def get_current_user(
    credentials: BearerCredentials,
    auth_service: AuthServiceDependency,
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise authentication_required()
    return await auth_service.get_user_from_token(credentials.credentials)


CurrentUser = Annotated[User, Depends(get_current_user)]
