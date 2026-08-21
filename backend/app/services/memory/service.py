"""Application-owned Memory persistence and Inspector operations."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.memory import Memory, MemoryStatus
from app.repositories.memory_repository import MemoryRepository
from app.schemas.memory import MemoryCandidate, MemoryPage, MemoryResponse


class MemoryService:
    def __init__(self, session: AsyncSession, memories: MemoryRepository) -> None:
        self._session = session
        self._memories = memories

    async def store_candidates(
        self,
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
        candidates: list[MemoryCandidate],
        *,
        extraction_job_id: uuid.UUID | None = None,
        source_message_ids: list[uuid.UUID] | None = None,
    ) -> None:
        """Persist validated candidates; lifecycle resolution is deliberately M4 scope."""
        for candidate in candidates:
            self._memories.add(
                Memory(
                    user_id=user_id,
                    source_conversation_id=conversation_id,
                    extraction_job_id=extraction_job_id,
                    source_message_ids=(
                        [str(message_id) for message_id in source_message_ids]
                        if source_message_ids is not None
                        else None
                    ),
                    type=candidate.type,
                    subject=candidate.subject,
                    content=candidate.content,
                    structured_value=candidate.structured_value,
                    confidence=candidate.confidence,
                    importance=candidate.importance,
                    reason=candidate.reason,
                    status=MemoryStatus.ACTIVE,
                )
            )

    async def list(self, user_id: uuid.UUID, limit: int) -> MemoryPage:
        items = await self._memories.list_for_user(user_id, limit)
        return MemoryPage(items=[MemoryResponse.model_validate(item) for item in items])

    async def delete(self, user_id: uuid.UUID, memory_id: uuid.UUID) -> bool:
        memory = await self._memories.get_for_user(memory_id, user_id)
        if memory is None:
            return False
        # Soft deletion preserves the audit trail required by the memory lifecycle.
        memory.status = MemoryStatus.DELETED
        await self._session.commit()
        return True
