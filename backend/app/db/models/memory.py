"""Persistent user memories produced by the extraction pipeline."""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Float,
    Index,
    PrimaryKeyConstraint,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class MemoryType(StrEnum):
    PROFILE = "profile"
    PREFERENCE = "preference"
    GOAL = "goal"
    EPISODIC = "episodic"


class MemoryStatus(StrEnum):
    ACTIVE = "active"
    SUPERSEDED = "superseded"
    EXPIRED = "expired"
    DELETED = "deleted"


class Memory(Base):
    """A validated long-term fact owned directly by one user."""

    __tablename__ = "memories"
    __table_args__ = (
        PrimaryKeyConstraint("id", name="pk_memories"),
        CheckConstraint(
            "type IN ('profile','preference','goal','episodic')", name="ck_memories_type"
        ),
        CheckConstraint(
            "status IN ('active','superseded','expired','deleted')", name="ck_memories_status"
        ),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_memories_confidence"),
        CheckConstraint("importance >= 0 AND importance <= 1", name="ck_memories_importance"),
        Index("ix_memories_user_status_updated_at", "user_id", "status", "updated_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    source_conversation_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    extraction_job_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    source_message_ids: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    subject: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    structured_value: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    importance: Mapped[float] = mapped_column(Float, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    valid_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
