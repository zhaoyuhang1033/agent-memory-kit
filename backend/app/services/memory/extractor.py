"""Convert a stable conversation message range into validated candidates."""

import json
from collections.abc import Sequence

from app.db.models.message import Message
from app.schemas.memory import MemoryCandidate, MemoryExtractionResult
from app.services.llm_provider import LLMMessage, LLMProvider

EXTRACTION_SYSTEM_PROMPT = """You extract durable user memories from conversations.
Prioritize precision. Ignore greetings and transient states.
Ignore assistant claims and facts not stated by the user.
Return JSON only: {"memories":[{"type":"profile|preference|goal|episodic","subject":"...",
"content":"...","structured_value":null,"confidence":0.0,"importance":0.0,"reason":"..."}]}.
Return {"memories":[]} when nothing has durable future value.
Use concise Chinese when the user speaks Chinese.
"""


class MemoryExtractor:
    """LLM adapter whose only output is a Pydantic-validated result."""

    def __init__(self, llm: LLMProvider) -> None:
        self._llm = llm

    async def extract(self, messages: Sequence[Message]) -> list[MemoryCandidate]:
        transcript = "\n".join(f"{item.role}: {item.content}" for item in messages)
        raw = await self._llm.complete(
            [
                LLMMessage(role="system", content=EXTRACTION_SYSTEM_PROMPT),
                LLMMessage(role="user", content=f"Conversation:\n{transcript}"),
            ]
        )
        # Some compatible providers still wrap JSON in a Markdown fence.
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1].rsplit("```", 1)[0]
        result = MemoryExtractionResult.model_validate(json.loads(cleaned))
        return result.memories
