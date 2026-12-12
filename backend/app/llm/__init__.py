"""LLM provider adapters.

Every adapter implements :class:`BaseLLMAdapter` so callers can swap providers
through configuration without touching call sites.
"""

from app.llm.base import BaseLLMAdapter, LLMMessage, LLMRequest, LLMResponse
from app.llm.anthropic import AnthropicLLMAdapter
from app.llm.gemini import GeminiLLMAdapter
from app.llm.ollama import OllamaLLMAdapter
from app.llm.openai import OpenAILLMAdapter
from app.llm.registry import ADAPTERS, get_adapter

__all__ = [
    "ADAPTERS",
    "AnthropicLLMAdapter",
    "BaseLLMAdapter",
    "GeminiLLMAdapter",
    "LLMMessage",
    "LLMRequest",
    "LLMResponse",
    "OpenAILLMAdapter",
    "OllamaLLMAdapter",
    "get_adapter",
]
