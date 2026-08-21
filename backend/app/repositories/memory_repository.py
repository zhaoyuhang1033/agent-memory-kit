"""User-scoped persistence operations for long-term memories."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.memory import Memory, MemoryStatus


class MemoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    def add(self, memory: Memory) -> None:
        self._session.add(memory)

    async def list_for_user(self, user_id: uuid.UUID, limit: int) -> list[Memory]:
        result = await self._session.execute(
            select(Memory)
            .where(Memory.user_id == user_id, Memory.status != MemoryStatus.DELETED)
            .order_by(Memory.updated_at.desc(), Memory.id.desc())
            .limit(limit)
        )
        return list(result.scalars())

    async def get_for_user(self, memory_id: uuid.UUID, user_id: uuid.UUID) -> Memory | None:
        result = await self._session.execute(
            select(Memory).where(Memory.id == memory_id, Memory.user_id == user_id)
        )
        return result.scalar_one_or_none()
