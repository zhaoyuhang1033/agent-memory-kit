import json
import logging
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.config import Settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LLMMessage:
    role: str
    content: str


class LLMProvider(Protocol):
    def stream(self, messages: Sequence[LLMMessage]) -> AsyncIterator[str]: ...

    async def complete(self, messages: Sequence[LLMMessage]) -> str: ...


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
        self._log_request(url, payload)
        timeout = httpx.Timeout(self._settings.llm_timeout_seconds)
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as response:
                response.raise_for_status()
                self._log_response(response.status_code, streaming=True)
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

    async def complete(self, messages: Sequence[LLMMessage]) -> str:
        """Return one non-streaming response for structured background work."""
        if self._settings.llm_api_key is None:
            raise LLMConfigurationError("LLM_API_KEY is not configured.")
        headers = {"Authorization": f"Bearer {self._settings.llm_api_key.get_secret_value()}"}
        payload = {
            "model": self._settings.llm_model,
            "messages": [message.__dict__ for message in messages],
            "stream": False,
            "response_format": {"type": "json_object"},
        }
        url = f"{self._settings.llm_base_url.rstrip('/')}/chat/completions"
        self._log_request(url, payload)
        async with httpx.AsyncClient(timeout=self._settings.llm_timeout_seconds) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
        self._log_response(response.status_code, streaming=False)
        return str(response.json()["choices"][0]["message"]["content"])

    def _log_request(self, url: str, payload: dict[str, object]) -> None:
        """Log the complete JSON body without ever exposing authorization secrets."""
        if not self._settings.llm_log_requests:
            return
        logger.info(
            "llm_api_request method=POST url=%s authorization=Bearer *** body=%s",
            url,
            json.dumps(payload, ensure_ascii=False, indent=2),
        )

    def _log_response(self, status_code: int, *, streaming: bool) -> None:
        if self._settings.llm_log_requests:
            logger.info(
                "llm_api_response status_code=%s streaming=%s",
                status_code,
                streaming,
            )
