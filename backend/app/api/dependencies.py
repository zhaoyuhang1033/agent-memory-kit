from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import authentication_required
from app.db.models.user import User
from app.db.session import get_db_session
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.memory_job_repository import MemoryJobRepository
from app.repositories.memory_repository import MemoryRepository
from app.repositories.message_repository import MessageRepository
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.chat_service import ChatService
from app.services.conversation_service import ConversationService
from app.services.llm_provider import LLMProvider, OpenAICompatibleProvider
from app.services.memory.service import MemoryService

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


def get_conversation_service(session: DatabaseSession) -> ConversationService:
    return ConversationService(
        session,
        ConversationRepository(session),
        MessageRepository(session),
        MemoryJobRepository(session),
    )


ConversationServiceDependency = Annotated[
    ConversationService,
    Depends(get_conversation_service),
]


def get_llm_provider(settings: AppSettings) -> LLMProvider:
    return OpenAICompatibleProvider(settings)


LLMProviderDependency = Annotated[LLMProvider, Depends(get_llm_provider)]


def get_chat_service(
    session: DatabaseSession, llm: LLMProviderDependency, settings: AppSettings
) -> ChatService:
    return ChatService(
        session,
        ConversationRepository(session),
        MessageRepository(session),
        llm,
        MemoryJobRepository(session),
        settings.memory_extraction_delay_seconds,
    )


ChatServiceDependency = Annotated[ChatService, Depends(get_chat_service)]


def get_memory_service(session: DatabaseSession) -> MemoryService:
    return MemoryService(session, MemoryRepository(session))


MemoryServiceDependency = Annotated[MemoryService, Depends(get_memory_service)]
