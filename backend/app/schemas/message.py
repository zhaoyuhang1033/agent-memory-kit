import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.db.models.message import MessageRole, MessageStatus


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role: MessageRole
    content: str
    status: MessageStatus
    created_at: datetime
    updated_at: datetime


class MessagePage(BaseModel):
    items: list[MessageResponse]
    next_cursor: str | None
