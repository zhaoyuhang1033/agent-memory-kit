import uuid
from datetime import UTC, datetime

import pytest

from app.core.cursor import decode_cursor, encode_cursor
from app.core.exceptions import AppError


def test_cursor_round_trip() -> None:
    timestamp = datetime.now(UTC)
    item_id = uuid.uuid4()

    encoded = encode_cursor(timestamp, item_id, scope="conversations:active")
    decoded = decode_cursor(encoded, expected_scope="conversations:active")

    assert decoded.timestamp == timestamp
    assert decoded.item_id == item_id


def test_cursor_rejects_wrong_scope() -> None:
    encoded = encode_cursor(datetime.now(UTC), uuid.uuid4(), scope="conversations:active")

    with pytest.raises(AppError, match="cursor is invalid"):
        decode_cursor(encoded, expected_scope="conversations:archived")


def test_cursor_rejects_invalid_encoding() -> None:
    with pytest.raises(AppError, match="cursor is invalid"):
        decode_cursor("not-valid-base64!", expected_scope="conversations:active")
