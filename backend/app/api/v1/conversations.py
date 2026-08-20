import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.api.dependencies import ConversationServiceDependency, CurrentUser
from app.db.models.conversation import ConversationStatus
from app.schemas.conversation import (
    ConversationCreate,
    ConversationPage,
    ConversationResponse,
    ConversationUpdate,
)
from app.schemas.message import MessagePage

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    data: ConversationCreate,
    user: CurrentUser,
    service: ConversationServiceDependency,
) -> ConversationResponse:
    conversation = await service.create(user.id, data)
    return ConversationResponse.model_validate(conversation)


@router.get("", response_model=ConversationPage)
async def list_conversations(
    user: CurrentUser,
    service: ConversationServiceDependency,
    conversation_status: Annotated[ConversationStatus, Query(alias="status")] = (
        ConversationStatus.ACTIVE
    ),
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: Annotated[str | None, Query(max_length=1024)] = None,
) -> ConversationPage:
    return await service.list(user.id, conversation_status, limit, cursor)


@router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: uuid.UUID,
    user: CurrentUser,
    service: ConversationServiceDependency,
) -> ConversationResponse:
    conversation = await service.get(user.id, conversation_id)
    return ConversationResponse.model_validate(conversation)


@router.patch("/{conversation_id}", response_model=ConversationResponse)
async def update_conversation(
    conversation_id: uuid.UUID,
    data: ConversationUpdate,
    user: CurrentUser,
    service: ConversationServiceDependency,
) -> ConversationResponse:
    conversation = await service.update(user.id, conversation_id, data)
    return ConversationResponse.model_validate(conversation)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: uuid.UUID,
    user: CurrentUser,
    service: ConversationServiceDependency,
) -> Response:
    await service.delete(user.id, conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{conversation_id}/messages", response_model=MessagePage)
async def list_messages(
    conversation_id: uuid.UUID,
    user: CurrentUser,
    service: ConversationServiceDependency,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    cursor: Annotated[str | None, Query(max_length=1024)] = None,
) -> MessagePage:
    return await service.list_messages(user.id, conversation_id, limit, cursor)
