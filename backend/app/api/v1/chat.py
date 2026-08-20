import json
import uuid
from collections.abc import AsyncIterator

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.api.dependencies import ChatServiceDependency, CurrentUser
from app.schemas.chat import ChatRequest

router = APIRouter(prefix="/conversations", tags=["chat"])


def encode_sse(event: str, data: dict[str, str]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("/{conversation_id}/messages", response_class=StreamingResponse)
async def send_message(
    conversation_id: uuid.UUID,
    data: ChatRequest,
    user: CurrentUser,
    service: ChatServiceDependency,
) -> StreamingResponse:
    await service.validate_conversation(user.id, conversation_id)

    async def event_stream() -> AsyncIterator[str]:
        async for event, payload in service.stream_reply(user.id, conversation_id, data.content):
            yield encode_sse(event, payload)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
