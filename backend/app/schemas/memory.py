"""Validated extraction output and public Memory API representations."""

import uuid
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.db.models.memory import MemoryStatus, MemoryType

Score = Annotated[float, Field(ge=0, le=1)]


class MemoryCandidate(BaseModel):
    """A high-precision long-term memory proposed by the LLM."""

    type: MemoryType
    subject: Annotated[str, Field(min_length=1, max_length=200)]
    content: Annotated[str, Field(min_length=1, max_length=4000)]
    structured_value: dict[str, Any] | None = None
    confidence: Score
    importance: Score
    reason: Annotated[str, Field(max_length=1000)] | None = None

    @field_validator("subject", "content", "reason", mode="before")
    @classmethod
    def strip_text(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class MemoryExtractionResult(BaseModel):
    memories: list[MemoryCandidate] = Field(default_factory=list, max_length=5)


class MemoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_conversation_id: uuid.UUID
    extraction_job_id: uuid.UUID | None
    source_message_ids: list[str] | None
    type: MemoryType
    subject: str
    content: str
    structured_value: dict[str, Any] | None
    confidence: float
    importance: float
    reason: str | None
    status: MemoryStatus
    valid_from: datetime | None
    valid_until: datetime | None
    created_at: datetime
    updated_at: datetime


class MemoryPage(BaseModel):
    items: list[MemoryResponse]
