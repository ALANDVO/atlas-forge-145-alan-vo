"""Ollama LLM adapter."""

from __future__ import annotations

import abc
import asyncio
import json
import logging
from typing import Any

import httpx

from app.llm.base import BaseLLMAdapter, LLMError, LLMMessage, LLMRequest, LLMResponse

logger = logging.getLogger(__name__)


class OllamaLLMAdapter(BaseLLMAdapter):
    """Adapter for local Ollama API endpoints.

    Ollama runs locally and provides OpenAI-compatible endpoints for local models.
    """

    name: str = "ollama"

    def __init__(self, model: str, base_url: str | None = None, api_key: str | None = None):
        super().__init__(model=model, base_url=base_url, api_key=api_key)
        # Ollama typically runs locally; if no base_url provided, default to localhost
        self._base_url = base_url or "http://localhost:11434"
        self._api_key = api_key or ""
        # Ollama often doesn't require auth, but we set a minimal header if key provided
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            headers=self._default_headers(),
            timeout=120.0,
        )

    def _default_headers(self) -> dict[str, str]:
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    async def complete(self, request: LLMRequest) -> LLMResponse:
        """Run one completion against an Ollama API endpoint."""
        payload = self._build_payload(request)

        try:
            response = await self._client.post("/api/chat", json=payload)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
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
            "stream": False,
            "options": {
                "temperature": request.temperature,
                "num_ctx": 8192,
            },
        }
        # Remove None values
        return {k: v for k, v in payload.items() if v is not None}

    def _parse_response(self, data: dict[str, Any]) -> LLMResponse:
        message = data.get("message", {})
        text = message.get("content", "")
        model = data.get("model", self.model)
        provider = self.name
        # Ollama uses 'done_reason' for finish reason
        done_reason = data.get("done_reason")
        if done_reason == "stop":
            finish_reason = "stop"
        elif done_reason == "length":
            finish_reason = "max_tokens"
        else:
            finish_reason = done_reason or "stop"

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
