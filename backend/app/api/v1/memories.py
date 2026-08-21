"""Authenticated Memory Inspector API."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from app.api.dependencies import CurrentUser, MemoryServiceDependency
from app.core.exceptions import memory_not_found
from app.schemas.memory import MemoryPage

router = APIRouter(prefix="/memories", tags=["memories"])


@router.get("", response_model=MemoryPage)
async def list_memories(
    user: CurrentUser,
    service: MemoryServiceDependency,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
) -> MemoryPage:
    return await service.list(user.id, limit)


@router.delete("/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_memory(
    memory_id: uuid.UUID, user: CurrentUser, service: MemoryServiceDependency
) -> Response:
    # A missing or foreign memory is intentionally indistinguishable.
    if not await service.delete(user.id, memory_id):
        raise memory_not_found()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
