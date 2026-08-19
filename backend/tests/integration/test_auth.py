from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.config import get_settings
from app.db.session import get_db_session
from app.main import create_app


@pytest.fixture
async def auth_client() -> AsyncIterator[AsyncClient]:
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
            yield client

        await session.close()
        await transaction.rollback()
    await engine.dispose()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_register_login_and_current_user(auth_client: AsyncClient) -> None:
    register_response = await auth_client.post(
        "/api/v1/auth/register",
        json={"email": "  USER.ONE@Example.COM ", "password": "password123"},
    )
    assert register_response.status_code == 201
    assert register_response.json()["email"] == "user.one@example.com"
    assert "password_hash" not in register_response.json()

    duplicate_response = await auth_client.post(
        "/api/v1/auth/register",
        json={"email": "user.one@example.com", "password": "password456"},
    )
    assert duplicate_response.status_code == 409
    assert duplicate_response.json()["error"]["code"] == "email_already_registered"

    login_response = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": "USER.ONE@example.com", "password": "password123"},
    )
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]

    me_response = await auth_client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_response.status_code == 200
    assert me_response.json()["id"] == register_response.json()["id"]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_login_failures_are_indistinguishable(auth_client: AsyncClient) -> None:
    await auth_client.post(
        "/api/v1/auth/register",
        json={"email": "known@example.com", "password": "password123"},
    )

    wrong_password = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": "known@example.com", "password": "wrong-password"},
    )
    unknown_user = await auth_client.post(
        "/api/v1/auth/login",
        json={"email": "unknown@example.com", "password": "wrong-password"},
    )

    assert wrong_password.status_code == unknown_user.status_code == 401
    assert wrong_password.json() == unknown_user.json()


@pytest.mark.integration
@pytest.mark.asyncio
async def test_tokens_resolve_to_their_own_users(auth_client: AsyncClient) -> None:
    tokens: list[str] = []
    user_ids: list[str] = []
    for index in (1, 2):
        registered = await auth_client.post(
            "/api/v1/auth/register",
            json={"email": f"user{index}@example.com", "password": "password123"},
        )
        logged_in = await auth_client.post(
            "/api/v1/auth/login",
            json={"email": f"user{index}@example.com", "password": "password123"},
        )
        user_ids.append(registered.json()["id"])
        tokens.append(logged_in.json()["access_token"])

    responses = [
        await auth_client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        for token in tokens
    ]

    assert [response.json()["id"] for response in responses] == user_ids
    assert user_ids[0] != user_ids[1]
