import pytest
from pydantic import ValidationError

from app.schemas.conversation import ConversationCreate, ConversationUpdate


def test_create_normalizes_title() -> None:
    data = ConversationCreate(title="  Project discussion  ")

    assert data.title == "Project discussion"


def test_update_requires_at_least_one_field() -> None:
    with pytest.raises(ValidationError):
        ConversationUpdate()


def test_update_rejects_null_fields() -> None:
    with pytest.raises(ValidationError):
        ConversationUpdate(title=None)


def test_title_cannot_be_blank() -> None:
    with pytest.raises(ValidationError):
        ConversationCreate(title="   ")
