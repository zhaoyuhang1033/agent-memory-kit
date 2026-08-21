import json
from collections.abc import AsyncIterator, Sequence

import pytest
from pydantic import ValidationError

from app.db.models.message import Message, MessageRole, MessageStatus
from app.schemas.memory import MemoryCandidate
from app.services.llm_provider import LLMMessage
from app.services.memory.extractor import MemoryExtractor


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


@pytest.mark.asyncio
async def test_extractor_accepts_empty_result() -> None:
    assert await MemoryExtractor(ExtractionStub({"memories": []})).extract([]) == []
