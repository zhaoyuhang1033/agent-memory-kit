import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.config import get_settings
from app.db.models.message import Message, MessageRole, MessageStatus
from app.db.session import get_db_session
from app.main import create_app


@dataclass
class ConversationTestContext:
    client: AsyncClient
    session: AsyncSession


@pytest.fixture
async def conversation_context() -> AsyncIterator[ConversationTestContext]:
    engine = create_async_engine(get_settings().database_url, pool_pre_ping=True)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        session = AsyncSession(bind=connection, join_transaction_mode="create_savepoint")

        async def override_db_session() -> AsyncIterator[AsyncSession]:
            yield session

        application = create_app()
        application.dependency_overrides[get_db_session] = override_db_session
        transport = ASGITransport(app=application)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield ConversationTestContext(client=client, session=session)

        await session.close()
        await transaction.rollback()
    await engine.dispose()


async def create_user_token(client: AsyncClient, email: str) -> str:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "password123"},
    )
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "password123"},
    )
    return str(response.json()["access_token"])


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.integration
@pytest.mark.asyncio
async def test_conversation_crud_and_cursor_pagination(
    conversation_context: ConversationTestContext,
) -> None:
    client = conversation_context.client
    token = await create_user_token(client, "conversation-owner@example.com")
    headers = auth_headers(token)

    first = await client.post("/api/v1/conversations", json={}, headers=headers)
    assert first.status_code == 201
    assert first.json()["title"] == "New conversation"

    for title in ("Second", "Third"):
        response = await client.post(
            "/api/v1/conversations", json={"title": f"  {title}  "}, headers=headers
        )
        assert response.status_code == 201

    page_one = await client.get("/api/v1/conversations?limit=2", headers=headers)
    assert page_one.status_code == 200
    assert len(page_one.json()["items"]) == 2
    assert page_one.json()["next_cursor"] is not None

    page_two = await client.get(
        "/api/v1/conversations",
        params={"limit": 2, "cursor": page_one.json()["next_cursor"]},
        headers=headers,
    )
    assert len(page_two.json()["items"]) == 1
    assert page_two.json()["next_cursor"] is None

    conversation_id = first.json()["id"]
    updated = await client.patch(
        f"/api/v1/conversations/{conversation_id}",
        json={"title": " Renamed ", "status": "archived"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Renamed"
    assert updated.json()["status"] == "archived"

    archived = await client.get("/api/v1/conversations?status=archived", headers=headers)
    assert [item["id"] for item in archived.json()["items"]] == [conversation_id]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_conversations_and_messages_are_user_isolated(
    conversation_context: ConversationTestContext,
) -> None:
    client = conversation_context.client
    token_a = await create_user_token(client, "owner-a@example.com")
    token_b = await create_user_token(client, "owner-b@example.com")
    headers_a = auth_headers(token_a)
    headers_b = auth_headers(token_b)

    created = await client.post(
        "/api/v1/conversations", json={"title": "Private"}, headers=headers_a
    )
    conversation_id = created.json()["id"]

    for method in ("get", "patch", "delete"):
        request = getattr(client, method)
        kwargs = {"json": {"title": "Intrusion"}} if method == "patch" else {}
        response = await request(
            f"/api/v1/conversations/{conversation_id}", headers=headers_b, **kwargs
        )
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "conversation_not_found"

    messages = await client.get(
        f"/api/v1/conversations/{conversation_id}/messages", headers=headers_b
    )
    assert messages.status_code == 404


@pytest.mark.integration
@pytest.mark.asyncio
async def test_delete_explicitly_removes_owned_messages(
    conversation_context: ConversationTestContext,
) -> None:
    client = conversation_context.client
    session = conversation_context.session
    token = await create_user_token(client, "delete-owner@example.com")
    headers = auth_headers(token)
    created = await client.post("/api/v1/conversations", json={}, headers=headers)
    conversation_id = created.json()["id"]
    me = await client.get("/api/v1/auth/me", headers=headers)
    user_id = uuid.UUID(me.json()["id"])

    session.add(
        Message(
            user_id=user_id,
            conversation_id=conversation_id,
            role=MessageRole.USER,
            content="Persisted message",
            status=MessageStatus.COMPLETED,
        )
    )
    await session.commit()

    history = await client.get(
        f"/api/v1/conversations/{conversation_id}/messages", headers=headers
    )
    assert [item["content"] for item in history.json()["items"]] == ["Persisted message"]

    deleted = await client.delete(
        f"/api/v1/conversations/{conversation_id}", headers=headers
    )
    assert deleted.status_code == 204

    remaining = await session.execute(
        select(Message).where(Message.conversation_id == conversation_id)
    )
    assert remaining.scalar_one_or_none() is None


@pytest.mark.integration
@pytest.mark.asyncio
async def test_conversation_tables_have_no_physical_foreign_keys(
    conversation_context: ConversationTestContext,
) -> None:
    result = await conversation_context.session.execute(
        text(
            """
            SELECT count(*)
            FROM pg_constraint
            WHERE contype = 'f'
              AND conrelid IN ('conversations'::regclass, 'messages'::regclass)
            """
        )
    )

    assert result.scalar_one() == 0
