import uuid

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cursor import CursorPosition
from app.db.models.conversation import Conversation, ConversationStatus


class ConversationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def add(self, conversation: Conversation) -> None:
        self._session.add(conversation)

    async def get_for_user(
        self, conversation_id: uuid.UUID, user_id: uuid.UUID
    ) -> Conversation | None:
        result = await self._session.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        user_id: uuid.UUID,
        status: ConversationStatus,
        limit: int,
        cursor: CursorPosition | None,
    ) -> list[Conversation]:
        statement = select(Conversation).where(
            Conversation.user_id == user_id,
            Conversation.status == status,
        )
        if cursor is not None:
            statement = statement.where(
                or_(
                    Conversation.updated_at < cursor.timestamp,
                    and_(
                        Conversation.updated_at == cursor.timestamp,
                        Conversation.id < cursor.item_id,
                    ),
                )
            )
        result = await self._session.execute(
            statement.order_by(Conversation.updated_at.desc(), Conversation.id.desc()).limit(limit)
        )
        return list(result.scalars())

    async def delete(self, conversation: Conversation) -> None:
        await self._session.delete(conversation)
