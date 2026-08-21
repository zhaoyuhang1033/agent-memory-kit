import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import conversation_not_found
from app.db.models.conversation import Conversation
from app.db.models.message import Message, MessageRole, MessageStatus
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.memory_job_repository import MemoryJobRepository
from app.repositories.message_repository import MessageRepository
from app.services.llm_provider import LLMMessage, LLMProvider

CONTEXT_MESSAGE_LIMIT = 50


class ChatService:
    def __init__(
        self,
        session: AsyncSession,
        conversations: ConversationRepository,
        messages: MessageRepository,
        llm: LLMProvider,
        memory_jobs: MemoryJobRepository | None = None,
        extraction_delay_seconds: int = 15,
    ) -> None:
        self._session = session
        self._conversations = conversations
        self._messages = messages
        self._llm = llm
        self._memory_jobs = memory_jobs
        self._extraction_delay_seconds = extraction_delay_seconds

    async def validate_conversation(self, user_id: uuid.UUID, conversation_id: uuid.UUID) -> None:
        if await self._conversations.get_for_user(conversation_id, user_id) is None:
            raise conversation_not_found()

    async def stream_reply(
        self, user_id: uuid.UUID, conversation_id: uuid.UUID, content: str
    ) -> AsyncIterator[tuple[str, dict[str, str]]]:
        conversation = await self._conversations.get_for_user(conversation_id, user_id)
        if conversation is None:
            raise conversation_not_found()

        context = await self._messages.list_context(user_id, conversation_id, CONTEXT_MESSAGE_LIMIT)
        user_message = self._new_message(
            user_id, conversation_id, MessageRole.USER, content, MessageStatus.COMPLETED
        )
        assistant = self._new_message(
            user_id, conversation_id, MessageRole.ASSISTANT, "", MessageStatus.STREAMING
        )
        self._messages.add(user_message)
        self._messages.add(assistant)
        self._touch(conversation)
        await self._session.commit()

        yield (
            "message.start",
            {
                "message_id": str(assistant.id),
                "user_message_id": str(user_message.id),
            },
        )

        prompt = [LLMMessage(role=item.role, content=item.content) for item in context]
        prompt.append(LLMMessage(role="user", content=content))
        chunks: list[str] = []
        try:
            async for delta in self._llm.stream(prompt):
                chunks.append(delta)
                yield "message.delta", {"delta": delta}
        except Exception:
            assistant.content = "".join(chunks)
            assistant.status = MessageStatus.FAILED
            self._touch(conversation)
            await self._session.commit()
            yield (
                "message.error",
                {
                    "message_id": str(assistant.id),
                    "code": "llm_stream_failed",
                    "message": "The assistant response could not be completed.",
                },
            )
            return

        assistant.content = "".join(chunks)
        assistant.status = MessageStatus.COMPLETED
        self._touch(conversation)
        if self._memory_jobs is not None:
            # Scheduling shares the message transaction: a completed reply can
            # never be committed without its durable extraction signal.
            await self._memory_jobs.schedule(
                user_id, conversation_id, self._extraction_delay_seconds
            )
        await self._session.commit()
        yield "message.done", {"message_id": str(assistant.id)}

    @staticmethod
    def _new_message(
        user_id: uuid.UUID,
        conversation_id: uuid.UUID,
        role: MessageRole,
        content: str,
        status: MessageStatus,
    ) -> Message:
        return Message(
            user_id=user_id,
            conversation_id=conversation_id,
            role=role,
            content=content,
            status=status,
        )

    @staticmethod
    def _touch(conversation: Conversation) -> None:
        conversation.updated_at = datetime.now(UTC)
