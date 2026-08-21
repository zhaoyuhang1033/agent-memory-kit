import uuid
from datetime import datetime

from sqlalchemy import and_, delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cursor import CursorPosition
from app.db.models.message import Message


class MessageRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def add(self, message: Message) -> None:
        self._session.add(message)

    async def list_context(
        self, user_id: uuid.UUID, conversation_id: uuid.UUID, limit: int
    ) -> list[Message]:
        result = await self._session.execute(
            select(Message)
            .where(
                Message.user_id == user_id,
                Message.conversation_id == conversation_id,
                Message.status == "completed",
            )
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(limit)
        )
        return list(reversed(result.scalars().all()))

    async def list_for_conversation(
        self,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
        limit: int,
        cursor: CursorPosition | None,
    ) -> list[Message]:
        statement = select(Message).where(
            Message.user_id == user_id,
            Message.conversation_id == conversation_id,
        )
        if cursor is not None:
            statement = statement.where(
                or_(
                    Message.created_at < cursor.timestamp,
                    and_(
                        Message.created_at == cursor.timestamp,
                        Message.id < cursor.item_id,
                    ),
                )
            )
        result = await self._session.execute(
            statement.order_by(Message.created_at.desc(), Message.id.desc()).limit(limit)
        )
        return list(result.scalars())

    async def delete_for_conversation(self, user_id: uuid.UUID, conversation_id: uuid.UUID) -> None:
        await self._session.execute(
            delete(Message).where(
                Message.user_id == user_id,
                Message.conversation_id == conversation_id,
            )
        )

    async def list_completed_range(
        self,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
        after: datetime | None,
        through: datetime,
    ) -> list[Message]:
        """Read the fixed extraction range; `through` is the job high-water mark."""
        filters = [
            Message.user_id == user_id,
            Message.conversation_id == conversation_id,
            Message.status == "completed",
            Message.created_at <= through,
        ]
        if after is not None:
            filters.append(Message.created_at > after)
        result = await self._session.execute(
            select(Message).where(*filters).order_by(Message.created_at, Message.id)
        )
        return list(result.scalars())

    async def latest_completed_at(
        self, user_id: uuid.UUID, conversation_id: uuid.UUID
    ) -> datetime | None:
        result = await self._session.execute(
            select(Message.created_at)
            .where(
                Message.user_id == user_id,
                Message.conversation_id == conversation_id,
                Message.status == "completed",
            )
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()
