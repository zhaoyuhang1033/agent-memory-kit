"""Atomic scheduling and leasing for conversation-scoped extraction jobs."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.memory_job import MemoryExtractionJob, MemoryJobStatus


class MemoryJobRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def schedule(self, user_id: uuid.UUID, conversation_id: uuid.UUID, delay: int) -> None:
        """Coalesce new activity into the conversation's single durable job."""
        # The advisory transaction lock also serializes the first insert, where
        # SELECT FOR UPDATE cannot lock a row that does not exist yet.
        await self._session.execute(
            select(func.pg_advisory_xact_lock(func.hashtext(str(conversation_id))))
        )
        result = await self._session.execute(
            select(MemoryExtractionJob)
            .where(MemoryExtractionJob.conversation_id == conversation_id)
            .with_for_update()
        )
        job = result.scalar_one_or_none()
        run_after = datetime.now(UTC) + timedelta(seconds=delay)
        if job is None:
            self._session.add(
                MemoryExtractionJob(
                    user_id=user_id,
                    conversation_id=conversation_id,
                    status=MemoryJobStatus.PENDING,
                    run_after=run_after,
                )
            )
            return
        # A running job keeps its stable high-water mark. The worker will requeue
        # it after success when messages arrived during processing.
        if job.status != MemoryJobStatus.PROCESSING:
            job.status = MemoryJobStatus.PENDING
            job.run_after = run_after
            job.last_error = None

    async def lease_due(self, limit: int, lease_seconds: int = 120) -> list[MemoryExtractionJob]:
        now = datetime.now(UTC)
        result = await self._session.execute(
            select(MemoryExtractionJob)
            .where(
                MemoryExtractionJob.run_after <= now,
                or_(
                    MemoryExtractionJob.status.in_(
                        [MemoryJobStatus.PENDING, MemoryJobStatus.FAILED]
                    ),
                    MemoryExtractionJob.lease_expires_at < now,
                ),
            )
            .order_by(MemoryExtractionJob.run_after)
            .with_for_update(skip_locked=True)
            .limit(limit)
        )
        jobs = list(result.scalars())
        for job in jobs:
            job.status = MemoryJobStatus.PROCESSING
            job.lease_expires_at = now + timedelta(seconds=lease_seconds)
            job.attempt_count += 1
        return jobs

    async def get_locked(self, job_id: uuid.UUID) -> MemoryExtractionJob | None:
        result = await self._session.execute(
            select(MemoryExtractionJob).where(MemoryExtractionJob.id == job_id).with_for_update()
        )
        return result.scalar_one_or_none()

    async def delete_for_conversation(self, user_id: uuid.UUID, conversation_id: uuid.UUID) -> None:
        await self._session.execute(
            delete(MemoryExtractionJob).where(
                MemoryExtractionJob.user_id == user_id,
                MemoryExtractionJob.conversation_id == conversation_id,
            )
        )
