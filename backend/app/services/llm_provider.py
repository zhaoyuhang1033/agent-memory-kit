import json
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.config import Settings


@dataclass(frozen=True)
class LLMMessage:
    role: str
    content: str


class LLMProvider(Protocol):
    def stream(self, messages: Sequence[LLMMessage]) -> AsyncIterator[str]: ...


class LLMConfigurationError(RuntimeError):
    pass


class OpenAICompatibleProvider:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def stream(self, messages: Sequence[LLMMessage]) -> AsyncIterator[str]:
        if self._settings.llm_api_key is None:
            raise LLMConfigurationError("LLM_API_KEY is not configured.")
        headers = {"Authorization": f"Bearer {self._settings.llm_api_key.get_secret_value()}"}
        payload = {
            "model": self._settings.llm_model,
            "messages": [message.__dict__ for message in messages],
            "stream": True,
        }
        url = f"{self._settings.llm_base_url.rstrip('/')}/chat/completions"
        timeout = httpx.Timeout(self._settings.llm_timeout_seconds)
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    chunk = json.loads(data)
                    delta = chunk["choices"][0].get("delta", {}).get("content")
                    if delta:
                        yield str(delta)
