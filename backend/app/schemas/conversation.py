import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.db.models.conversation import ConversationStatus

Title = Annotated[str, Field(min_length=1, max_length=200)]


def normalize_title(value: object) -> object:
    if isinstance(value, str):
        return value.strip()
    return value


class ConversationCreate(BaseModel):
    title: Title | None = None

    _normalize_title = field_validator("title", mode="before")(normalize_title)


class ConversationUpdate(BaseModel):
    title: Title | None = None
    status: ConversationStatus | None = None

    _normalize_title = field_validator("title", mode="before")(normalize_title)

    @model_validator(mode="after")
    def require_non_null_update(self) -> "ConversationUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("Updated fields cannot be null.")
        return self


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    status: ConversationStatus
    created_at: datetime
    updated_at: datetime


class ConversationPage(BaseModel):
    items: list[ConversationResponse]
    next_cursor: str | None
