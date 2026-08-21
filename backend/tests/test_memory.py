import json
import uuid
from collections.abc import AsyncIterator, Sequence
from typing import cast

import pytest
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.memory import Memory
from app.db.models.message import Message, MessageRole, MessageStatus
from app.repositories.memory_repository import MemoryRepository
from app.schemas.memory import MemoryCandidate, MemoryExtractionResult
from app.services.llm_provider import LLMMessage
from app.services.memory.extractor import EXTRACTION_SYSTEM_PROMPT, MemoryExtractor
from app.services.memory.service import MemoryService


class ExtractionStub:
    def __init__(self, response: dict[str, object]) -> None:
        self.response = response
        self.calls: list[list[LLMMessage]] = []

    async def complete(self, messages: Sequence[LLMMessage]) -> str:
        self.calls.append(list(messages))
        return json.dumps(self.response, ensure_ascii=False)

    async def stream(self, messages: Sequence[LLMMessage]) -> AsyncIterator[str]:
        if False:
            yield ""


class RecordingMemoryRepository:
    def __init__(self) -> None:
        self.items: list[Memory] = []

    def add(self, memory: Memory) -> None:
        self.items.append(memory)


def test_memory_candidate_validates_scores_and_strips_text() -> None:
    candidate = MemoryCandidate(
        type="goal",
        subject=" career ",
        content=" 用户希望从事 AI 工程。 ",
        confidence=0.9,
        importance=0.8,
    )
    assert candidate.subject == "career"
    assert candidate.content == "用户希望从事 AI 工程。"
    with pytest.raises(ValidationError):
        MemoryCandidate(
            type="goal", subject="career", content="content", confidence=1.1, importance=0.8
        )


def test_extraction_result_limits_candidate_count() -> None:
    candidate = MemoryCandidate(
        type="goal",
        subject="learning",
        content="用户正在长期学习 AI。",
        confidence=0.9,
        importance=0.8,
    )
    with pytest.raises(ValidationError):
        MemoryExtractionResult(memories=[candidate] * 6)


def test_prompt_rejects_secrets_and_unsupported_sensitive_inference() -> None:
    assert "passwords, API keys, tokens" in EXTRACTION_SYSTEM_PROMPT
    assert "Never infer sensitive traits" in EXTRACTION_SYSTEM_PROMPT
    assert "at most 5 candidates" in EXTRACTION_SYSTEM_PROMPT


@pytest.mark.asyncio
async def test_extractor_returns_validated_candidates() -> None:
    provider = ExtractionStub(
        {
            "memories": [
                {
                    "type": "preference",
                    "subject": "response_style",
                    "content": "用户偏好简洁回答。",
                    "confidence": 0.95,
                    "importance": 0.7,
                }
            ]
        }
    )
    message = Message(
        role=MessageRole.USER, content="我喜欢简洁回答", status=MessageStatus.COMPLETED
    )

    candidates = await MemoryExtractor(provider).extract([message])

    assert candidates[0].subject == "response_style"
    assert "user: 我喜欢简洁回答" in provider.calls[0][1].content
    assert f"message_id={message.id}" in provider.calls[0][1].content


@pytest.mark.asyncio
async def test_extractor_accepts_empty_result() -> None:
    assert await MemoryExtractor(ExtractionStub({"memories": []})).extract([]) == []


@pytest.mark.asyncio
async def test_store_candidates_persists_provenance() -> None:
    repository = RecordingMemoryRepository()
    service = MemoryService(cast(AsyncSession, object()), cast(MemoryRepository, repository))
    job_id = uuid.uuid4()
    message_ids = [uuid.uuid4(), uuid.uuid4()]
    candidate = MemoryCandidate(
        type="preference",
        subject="response_style",
        content="用户偏好简洁回答。",
        confidence=0.95,
        importance=0.7,
        reason="用户明确表达了长期回答偏好。",
    )

    await service.store_candidates(
        uuid.uuid4(),
        uuid.uuid4(),
        [candidate],
        extraction_job_id=job_id,
        source_message_ids=message_ids,
    )

    memory = repository.items[0]
    assert memory.extraction_job_id == job_id
    assert memory.source_message_ids == [str(item) for item in message_ids]
    assert memory.reason == candidate.reason
