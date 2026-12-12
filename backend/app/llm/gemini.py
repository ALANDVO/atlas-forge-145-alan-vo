"""Google Gemini LLM adapter."""

from __future__ import annotations

import abc
import asyncio
import json
import logging
from typing import Any

import httpx

from app.llm.base import BaseLLMAdapter, LLMError, LLMMessage, LLMRequest, LLMResponse

logger = logging.getLogger(__name__)


class GeminiLLMAdapter(BaseLLMAdapter):
    """Adapter for Google Gemini API endpoints.

    Gemini uses a generateContent endpoint with a different request/response format.
    """

    name: str = "gemini"

    def __init__(self, model: str, base_url: str | None = None, api_key: str | None = None):
        super().__init__(model=model, base_url=base_url, api_key=api_key)
        self._base_url = base_url or "https://generativelanguage.googleapis.com"
        self._api_key = api_key or ""
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            headers=self._default_headers(),
            timeout=60.0,
        )

    def _default_headers(self) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
        }

    async def complete(self, request: LLMRequest) -> LLMResponse:
        """Run one completion against a Gemini API endpoint."""
        payload = self._build_payload(request)

        url = f"{self._base_url}/v1beta/models/{self.model}:generateContent?key={self._api_key}"

        try:
            response = await self._client.post(url, json=payload)
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            # exc.response is the MagicMock; exc.response.text has the raw error JSON
            try:
                error_text = exc.response.text
                # The error text may contain the api_key marker; redact it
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
        # Gemini uses a parts-based message format
        parts: list[dict[str, str]] = []
        for msg in request.messages:
            parts.append({"text": msg.content})

        payload: dict[str, Any] = {
            "model": request.model or self.model,
            "contents": [{"role": "user", "parts": parts}],
            "temperature": request.temperature,
            "maxOutputTokens": request.max_tokens,
        }
        # Remove None values
        return {k: v for k, v in payload.items() if v is not None}

    def _parse_response(self, data: dict[str, Any]) -> LLMResponse:
        candidates = data.get("candidates", [])
        if not candidates:
            raise LLMError(provider=self.name, message="No candidates in response")

        candidate = candidates[0]
        content = candidate.get("content", {})
        text = content.get("parts", [{}])[0].get("text", "")
        model = data.get("model", self.model)
        provider = self.name
        finish_reason = candidate.get("finishReason")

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
