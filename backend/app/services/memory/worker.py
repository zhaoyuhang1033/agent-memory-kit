"""Durable polling worker for delayed, conversation-scoped extraction."""

import asyncio
import logging
import uuid
from datetime import UTC, datetime, timedelta

from app.core.config import get_settings
from app.db.models.memory_job import MemoryJobStatus
from app.db.session import async_session_factory
from app.repositories.memory_job_repository import MemoryJobRepository
from app.repositories.memory_repository import MemoryRepository
from app.repositories.message_repository import MessageRepository
from app.services.llm_provider import OpenAICompatibleProvider
from app.services.memory.extractor import MemoryExtractor
from app.services.memory.service import MemoryService

logger = logging.getLogger(__name__)


async def mark_job_failed(job_id: uuid.UUID, exc: BaseException) -> None:
    """Record failure in a fresh transaction even if the work transaction broke."""
    async with async_session_factory() as session:
        job = await MemoryJobRepository(session).get_locked(job_id)
        if job is None:
            logger.warning("memory_job_missing job_id=%s while recording failure", job_id)
            return
        job.status = MemoryJobStatus.FAILED
        job.last_error = f"{type(exc).__name__}: {exc}"[:2000]
        job.run_after = datetime.now(UTC) + timedelta(
            seconds=min(300, 2 ** min(job.attempt_count, 8))
        )
        job.lease_expires_at = None
        await session.commit()
        logger.info(
            "memory_job_failed job_id=%s attempt=%s retry_at=%s error=%s",
            job.id,
            job.attempt_count,
            job.run_after.isoformat(),
            job.last_error,
        )


async def process_job(job_id: uuid.UUID) -> None:
    """Process one fixed high-water range and only then advance its cursor."""
    settings = get_settings()
    logger.info("memory_job_started job_id=%s", job_id)
    try:
        async with async_session_factory() as session:
            jobs = MemoryJobRepository(session)
            job = await jobs.get_locked(job_id)
            if job is None:
                logger.warning("memory_job_missing job_id=%s", job_id)
                return
            messages = MessageRepository(session)
            high_water = await messages.latest_completed_at(job.user_id, job.conversation_id)
            logger.info(
                "memory_job_range job_id=%s conversation_id=%s after=%s through=%s",
                job.id,
                job.conversation_id,
                job.last_processed_at,
                high_water,
            )
            if high_water is None or high_water == job.last_processed_at:
                job.status = MemoryJobStatus.IDLE
                job.lease_expires_at = None
                await session.commit()
                logger.info("memory_job_idle job_id=%s reason=no_new_messages", job.id)
                return
            batch = await messages.list_completed_range(
                job.user_id, job.conversation_id, job.last_processed_at, high_water
            )
            logger.info("memory_job_extracting job_id=%s message_count=%s", job.id, len(batch))
            # Provider timeouts normally protect this call. The outer asyncio
            # timeout also covers parsing and compatible providers that ignore it.
            async with asyncio.timeout(settings.llm_timeout_seconds + 5):
                candidates = await MemoryExtractor(OpenAICompatibleProvider(settings)).extract(
                    batch
                )
            logger.info(
                "memory_job_extracted job_id=%s candidate_count=%s",
                job.id,
                len(candidates),
            )
            memory_service = MemoryService(session, MemoryRepository(session))
            await memory_service.store_candidates(
                job.user_id,
                job.conversation_id,
                candidates,
                extraction_job_id=job.id,
                source_message_ids=[message.id for message in batch],
            )
            job.last_processed_at = high_water
            # Newer messages require another delayed pass; otherwise the durable row is done.
            latest = await messages.latest_completed_at(job.user_id, job.conversation_id)
            if latest is not None and latest > high_water:
                job.status = MemoryJobStatus.PENDING
                job.run_after = datetime.now(UTC) + timedelta(
                    seconds=settings.memory_extraction_delay_seconds
                )
                job.lease_expires_at = None
            else:
                job.status = MemoryJobStatus.IDLE
                job.lease_expires_at = None
            await session.commit()
            logger.info(
                "memory_job_completed job_id=%s status=%s candidate_count=%s",
                job.id,
                job.status,
                len(candidates),
            )
    except Exception as exc:
        logger.exception("memory_job_exception job_id=%s", job_id)
        try:
            await mark_job_failed(job_id, exc)
        except Exception:
            logger.exception("memory_job_failure_recording_failed job_id=%s", job_id)


async def run_worker() -> None:
    """Continuously lease due jobs; multiple processes can safely run this loop."""
    settings = get_settings()
    logger.info(
        "memory_worker_started poll_seconds=%s batch_size=%s llm_timeout_seconds=%s",
        settings.memory_worker_poll_seconds,
        settings.memory_worker_batch_size,
        settings.llm_timeout_seconds,
    )
    while True:
        try:
            async with async_session_factory() as session:
                jobs = await MemoryJobRepository(session).lease_due(
                    settings.memory_worker_batch_size
                )
                job_ids = [job.id for job in jobs]
                await session.commit()
            if job_ids:
                logger.info("memory_jobs_leased count=%s job_ids=%s", len(job_ids), job_ids)
                await asyncio.gather(*(process_job(job_id) for job_id in job_ids))
                continue
        except Exception:
            # A transient polling/database error should not terminate the daemon.
            logger.exception("memory_worker_poll_failed")
        finally:
            await asyncio.sleep(settings.memory_worker_poll_seconds)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    asyncio.run(run_worker())
