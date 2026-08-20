import json

import pytest
from pydantic import ValidationError

from app.api.v1.chat import encode_sse
from app.schemas.chat import ChatRequest


def test_chat_request_trims_content() -> None:
    assert ChatRequest(content="  hello  ").content == "hello"


def test_chat_request_rejects_blank_content() -> None:
    with pytest.raises(ValidationError):
        ChatRequest(content="   ")


def test_encode_sse_preserves_unicode_and_event_boundary() -> None:
    encoded = encode_sse("message.delta", {"delta": "你好"})
    assert encoded.startswith("event: message.delta\ndata: ")
    assert encoded.endswith("\n\n")
    assert json.loads(encoded.split("data: ", 1)[1]) == {"delta": "你好"}
