import base64
import binascii
import json
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from app.core.exceptions import invalid_cursor

MAX_CURSOR_LENGTH = 1024


@dataclass(frozen=True)
class CursorPosition:
    timestamp: datetime
    item_id: uuid.UUID


def encode_cursor(timestamp: datetime, item_id: uuid.UUID, *, scope: str) -> str:
    payload = json.dumps(
        {"timestamp": timestamp.isoformat(), "id": str(item_id), "scope": scope},
        separators=(",", ":"),
    ).encode()
    return base64.urlsafe_b64encode(payload).rstrip(b"=").decode()


def decode_cursor(value: str, *, expected_scope: str) -> CursorPosition:
    if not value or len(value) > MAX_CURSOR_LENGTH:
        raise invalid_cursor()
    try:
        padding = "=" * (-len(value) % 4)
        raw = base64.b64decode(f"{value}{padding}", altchars=b"-_", validate=True)
        payload: Any = json.loads(raw)
        if not isinstance(payload, dict) or payload.get("scope") != expected_scope:
            raise ValueError
        timestamp = datetime.fromisoformat(payload["timestamp"])
        if timestamp.tzinfo is None:
            raise ValueError
        item_id = uuid.UUID(payload["id"])
    except (binascii.Error, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        raise invalid_cursor() from exc
    return CursorPosition(timestamp=timestamp, item_id=item_id)
