"""Adapter registry for LLM providers."""

from __future__ import annotations

from typing import Any, Dict

from app.llm.base import BaseLLMAdapter, LLMRequest, LLMResponse
from app.llm.openai import OpenAILLMAdapter
from app.llm.anthropic import AnthropicLLMAdapter
from app.llm.gemini import GeminiLLMAdapter
from app.llm.ollama import OllamaLLMAdapter

#: Registered adapter classes, keyed by provider name
ADAPTERS: Dict[str, type[BaseLLMAdapter]] = {
    "openai-compatible": OpenAILLMAdapter,
    "anthropic": AnthropicLLMAdapter,
    "gemini": GeminiLLMAdapter,
    "ollama": OllamaLLMAdapter,
}

#: Default adapter to use when none is specified
DEFAULT_ADAPTER: str = "openai-compatible"


def register_adapter(name: str, adapter_class: type[BaseLLMAdapter]) -> None:
    """Register an adapter class under a given provider name."""
    ADAPTERS[name] = adapter_class


def get_adapter(
    name: str | None = None,
    model: str | None = None,
    base_url: str | None = None,
    api_key: str | None = None,
) -> BaseLLMAdapter:
    """Instantiate and return a registered adapter.

    Args:
        name: Provider name (defaults to DEFAULT_ADAPTER).
        model: Model name override.
        base_url: Base URL override.
        api_key: API key override.

    Returns:
        An instance of a :class:`BaseLLMAdapter`.
    """
    provider = name or DEFAULT_ADAPTER
    adapter_class = ADAPTERS.get(provider)
    if adapter_class is None:
        raise ValueError(f"Unknown LLM provider: {provider}")
    kwargs: dict[str, Any] = {}
    if model is not None:
        kwargs["model"] = model
    if base_url is not None:
        kwargs["base_url"] = base_url
    if api_key is not None:
        kwargs["api_key"] = api_key
    return adapter_class(**kwargs)
