import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cursor import decode_cursor, encode_cursor
from app.core.exceptions import conversation_not_found
from app.db.models.conversation import Conversation, ConversationStatus
from app.db.models.message import Message
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.memory_job_repository import MemoryJobRepository
from app.repositories.message_repository import MessageRepository
from app.schemas.conversation import (
    ConversationCreate,
    ConversationPage,
    ConversationResponse,
    ConversationUpdate,
)
from app.schemas.message import MessagePage, MessageResponse

DEFAULT_CONVERSATION_TITLE = "New conversation"


class ConversationService:
    def __init__(
        self,
        session: AsyncSession,
        conversations: ConversationRepository,
        messages: MessageRepository,
        memory_jobs: MemoryJobRepository | None = None,
    ) -> None:
        self._session = session
        self._conversations = conversations
        self._messages = messages
        self._memory_jobs = memory_jobs

    async def create(self, user_id: uuid.UUID, data: ConversationCreate) -> Conversation:
        conversation = Conversation(
            user_id=user_id,
            title=data.title or DEFAULT_CONVERSATION_TITLE,
            status=ConversationStatus.ACTIVE,
        )
        self._conversations.add(conversation)
        await self._session.commit()
        await self._session.refresh(conversation)
        return conversation

    async def get(self, user_id: uuid.UUID, conversation_id: uuid.UUID) -> Conversation:
        conversation = await self._conversations.get_for_user(conversation_id, user_id)
        if conversation is None:
            raise conversation_not_found()
        return conversation

    async def list(
        self,
        user_id: uuid.UUID,
        status: ConversationStatus,
        limit: int,
        cursor_value: str | None,
    ) -> ConversationPage:
        cursor = (
            decode_cursor(cursor_value, expected_scope=f"conversations:{status}")
            if cursor_value
            else None
        )
        rows = await self._conversations.list_for_user(user_id, status, limit + 1, cursor)
        has_more = len(rows) > limit
        items = rows[:limit]
        next_cursor = None
        if has_more and items:
            last = items[-1]
            next_cursor = encode_cursor(
                last.updated_at,
                last.id,
                scope=f"conversations:{status}",
            )
        return ConversationPage(
            items=[ConversationResponse.model_validate(item) for item in items],
            next_cursor=next_cursor,
        )

    async def update(
        self,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
        data: ConversationUpdate,
    ) -> Conversation:
        conversation = await self.get(user_id, conversation_id)
        changed = False
        if "title" in data.model_fields_set and data.title != conversation.title:
            assert data.title is not None
            conversation.title = data.title
            changed = True
        if "status" in data.model_fields_set and data.status != conversation.status:
            assert data.status is not None
            conversation.status = data.status
            changed = True
        if changed:
            await self._session.commit()
            await self._session.refresh(conversation)
        return conversation

    async def delete(self, user_id: uuid.UUID, conversation_id: uuid.UUID) -> None:
        conversation = await self.get(user_id, conversation_id)
        await self._messages.delete_for_conversation(user_id, conversation_id)
        if self._memory_jobs is not None:
            await self._memory_jobs.delete_for_conversation(user_id, conversation_id)
        await self._conversations.delete(conversation)
        await self._session.commit()

    async def list_messages(
        self,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
        limit: int,
        cursor_value: str | None,
    ) -> MessagePage:
        await self.get(user_id, conversation_id)
        cursor = (
            decode_cursor(cursor_value, expected_scope=f"messages:{conversation_id}")
            if cursor_value
            else None
        )
        rows = await self._messages.list_for_conversation(
            user_id, conversation_id, limit + 1, cursor
        )
        has_more = len(rows) > limit
        newest_first: list[Message] = rows[:limit]
        next_cursor = None
        if has_more and newest_first:
            oldest = newest_first[-1]
            next_cursor = encode_cursor(
                oldest.created_at,
                oldest.id,
                scope=f"messages:{conversation_id}",
            )
        return MessagePage(
            items=[MessageResponse.model_validate(item) for item in reversed(newest_first)],
            next_cursor=next_cursor,
        )
