"""OpenAI-compatible LLM adapter."""

from __future__ import annotations

import abc
import asyncio
import json
import logging
from typing import Any

import httpx

from app.llm.base import BaseLLMAdapter, LLMError, LLMMessage, LLMRequest, LLMResponse

logger = logging.getLogger(__name__)


class OpenAILLMAdapter(BaseLLMAdapter):
    """Adapter for OpenAI-compatible API endpoints.

    Supports any endpoint conforming to the OpenAI chat completions format,
    including OpenAI itself, Anthropic via compatibility layer, Ollama, etc.
    """

    name: str = "openai-compatible"

    def __init__(self, model: str, base_url: str | None = None, api_key: str | None = None):
        super().__init__(model=model, base_url=base_url, api_key=api_key)
        self._base_url = base_url or "https://api.openai.com/v1"
        self._api_key = api_key or ""
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            headers=self._default_headers(),
            timeout=60.0,
        )

    def _default_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

    async def complete(self, request: LLMRequest) -> LLMResponse:
        """Run one completion against an OpenAI-compatible endpoint."""
        payload = self._build_payload(request)

        try:
            response = await self._client.post("/chat/completions", json=payload)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            # Redact any credentials from the response before raising
            try:
                error_text = exc.response.text
                redacted = self._redact_credentials(error_text)
            except Exception:
                redacted = self._redact_credentials(str(exc))
            raise LLMError(
                provider=self.name,
                message=f"HTTP {exc.response.status_code}: {redacted}",
                status_code=exc.response.status_code,
            ) from exc
        except httpx.RequestError as exc:
            raise LLMError(
                provider=self.name,
                message=str(exc),
            ) from exc

        data = response.json()
        return self._parse_response(data)

    def _build_payload(self, request: LLMRequest) -> dict[str, Any]:
        messages: list[dict[str, str]] = []
        for msg in request.messages:
            messages.append({"role": msg.role, "content": msg.content})

        payload: dict[str, Any] = {
            "model": request.model or self.model,
            "messages": messages,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }
        # Remove None values
        return {k: v for k, v in payload.items() if v is not None}

    def _parse_response(self, data: dict[str, Any]) -> LLMResponse:
        choices = data.get("choices", [])
        if not choices:
            raise LLMError(provider=self.name, message="No choices in response")

        choice = choices[0]
        finish_reason = choice.get("finish_reason")
        message = choice.get("message", {})

        text = message.get("content", "")
        model = data.get("model", self.model)
        provider = self.name

        return LLMResponse(
            text=text,
            model=model,
            provider=provider,
            finish_reason=finish_reason,
        )

    @staticmethod
    def _redact_credentials(text: str) -> str:
        """Strip anything that looks like a credential from an error string."""
        from app.llm.base import redact  # type: ignore[import]

        return redact(text)
