"""Tests for LLM provider adapters."""

import asyncio
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.llm.base import BaseLLMAdapter, LLMError, LLMMessage, LLMRequest, LLMResponse, redact
from app.llm.openai import OpenAILLMAdapter
from app.llm.anthropic import AnthropicLLMAdapter
from app.llm.gemini import GeminiLLMAdapter
from app.llm.ollama import OllamaLLMAdapter


def test_openai_adapter_describe():
    """Test that describe returns correct metadata."""
    adapter = OpenAILLMAdapter(model="gpt-4o-mini", api_key="sk-test123")
    desc = adapter.describe()
    assert desc["provider"] == "openai-compatible"
    assert desc["model"] == "gpt-4o-mini"
    assert desc["has_api_key"] is True


def test_openai_adapter_describe_no_key():
    """Test that describe has no key when no api_key given."""
    adapter = OpenAILLMAdapter(model="gpt-4o-mini")
    desc = adapter.describe()
    assert desc["provider"] == "openai-compatible"
    assert desc["model"] == "gpt-4o-mini"
    assert desc["has_api_key"] is False


def test_anthropic_adapter_describe():
    """Test that describe returns correct metadata."""
    adapter = AnthropicLLMAdapter(model="claude-3-opus-20240229", api_key="sk-ant-test123")
    desc = adapter.describe()
    assert desc["provider"] == "anthropic"
    assert desc["model"] == "claude-3-opus-20240229"
    assert desc["has_api_key"] is True


def test_anthropic_adapter_describe_no_key():
    """Test that describe has no key when no api_key given."""
    adapter = AnthropicLLMAdapter(model="claude-3-opus-20240229")
    desc = adapter.describe()
    assert desc["provider"] == "anthropic"
    assert desc["model"] == "claude-3-opus-20240229"
    assert desc["has_api_key"] is False


def test_gemini_adapter_describe():
    """Test that describe returns correct metadata."""
    adapter = GeminiLLMAdapter(model="gemini-1.5-flash", api_key="AIza-test123")
    desc = adapter.describe()
    assert desc["provider"] == "gemini"
    assert desc["model"] == "gemini-1.5-flash"
    assert desc["has_api_key"] is True


def test_gemini_adapter_describe_no_key():
    """Test that describe has no key when no api_key given."""
    adapter = GeminiLLMAdapter(model="gemini-1.5-flash")
    desc = adapter.describe()
    assert desc["provider"] == "gemini"
    assert desc["model"] == "gemini-1.5-flash"
    assert desc["has_api_key"] is False


def test_ollama_adapter_describe():
    """Test that describe returns correct metadata."""
    adapter = OllamaLLMAdapter(model="llama3.2")
    desc = adapter.describe()
    assert desc["provider"] == "ollama"
    assert desc["model"] == "llama3.2"
    assert desc["has_api_key"] is False


def test_ollama_adapter_describe_with_key():
    """Test that describe reports has_api_key True when key given."""
    adapter = OllamaLLMAdapter(model="llama3.2", api_key="sk-test123")
    desc = adapter.describe()
    assert desc["provider"] == "ollama"
    assert desc["model"] == "llama3.2"
    assert desc["has_api_key"] is True


def test_redact_with_api_key_marker():
    """Test the redact utility strips api_key= markers."""
    text = 'api_key=sk-live-test123'
    result = redact(text)
    assert "sk-live-test123" not in result
    assert "[redacted]" in result


def test_redact_with_authorization_marker():
    """Test the redact utility strips authorization markers."""
    text = 'Authorization: Bearer sk-test123'
    result = redact(text)
    assert "sk-test123" not in result
    assert "[redacted]" in result


def test_openai_adapter_complete_success():
    """Test complete() with a successful API response."""
    adapter = OpenAILLMAdapter(model="gpt-4o-mini", api_key="sk-test123")

    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {
        "id": "chatcmpl-test",
        "object": "chat.completion",
        "created": 1234567890,
        "model": "gpt-4o-mini",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": "Hello! How can I help?"},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
    }

    with patch.object(adapter._client, "post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        request = LLMRequest(
            messages=[LLMMessage(role="user", content="Hello")],
            model="gpt-4o-mini",
        )

        response = asyncio.run(adapter.complete(request))

    assert isinstance(response, LLMResponse)
    assert response.text == "Hello! How can I help?"
    assert response.model == "gpt-4o-mini"
    assert response.provider == "openai-compatible"
    assert response.finish_reason == "stop"


@pytest.mark.asyncio
async def test_openai_adapter_complete_success_async():
    """Test complete() async with a successful API response."""
    adapter = OpenAILLMAdapter(model="gpt-4o-mini", api_key="sk-test123")

    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {
        "id": "chatcmpl-test",
        "object": "chat.completion",
        "created": 1234567890,
        "model": "gpt-4o-mini",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": "Async hello!"},
                "finish_reason": "stop",
            }
        ],
    }

    with patch.object(adapter._client, "post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        request = LLMRequest(
            messages=[LLMMessage(role="user", content="Hi")],
        )

        response = await adapter.complete(request)

    assert isinstance(response, LLMResponse)
    assert response.text == "Async hello!"
    assert response.finish_reason == "stop"


@pytest.mark.asyncio
async def test_openai_adapter_complete_http_error_redacts_credentials():
    """Test that HTTP errors have credentials redacted via markers."""
    adapter = OpenAILLMAdapter(model="gpt-4o-mini", api_key="sk-live-test123")

    mock_response = MagicMock()
    from httpx import HTTPStatusError
    exc = HTTPStatusError(
        "Bad Request",
        request=MagicMock(),
        response=mock_response,
    )
    mock_response.raise_for_status.side_effect = exc
    # Use error text with a recognized redaction marker
    mock_response.text = '{"error": {"message": "api_key=sk-live-test123 is invalid", "type": "invalid_api_key"}}'

    with patch.object(adapter._client, "post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        try:
            await adapter.complete(LLMRequest(messages=[LLMMessage(role="user", content="Hi")]))
            assert False, "Should have raised LLMError"
        except LLMError as e:
            # Credentials should be redacted via the marker
            assert "sk-live-test123" not in str(e)
            # The error message should contain [redacted] from the marker
            assert "[redacted]" in str(e)


@pytest.mark.asyncio
async def test_openai_adapter_complete_http_401_redacts():
    """Test 401 error response redacts via authorization marker."""
    adapter = OpenAILLMAdapter(model="gpt-4o-mini", api_key="sk-test-key")

    mock_response = MagicMock()
    from httpx import HTTPStatusError
    exc = HTTPStatusError(
        "Unauthorized",
        request=MagicMock(),
        response=mock_response,
    )
    mock_response.raise_for_status.side_effect = exc
    # Use error text with authorization marker
    mock_response.text = '{"error": {"message": "authorization failed for api_key=sk-test-key", "type": "auth_error"}}'

    with patch.object(adapter._client, "post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        try:
            await adapter.complete(LLMRequest(messages=[LLMMessage(role="user", content="Hi")]))
            assert False, "Should have raised LLMError"
        except LLMError as e:
            assert "sk-test-key" not in str(e)
            assert "[redacted]" in str(e)


@pytest.mark.asyncio
async def test_openai_adapter_complete_api_error():
    """Test complete() raises LLMError on network failure."""
    adapter = OpenAILLMAdapter(model="gpt-4o-mini", api_key="sk-test123")

    from httpx import RequestError
    with patch.object(adapter._client, "post", new_callable=AsyncMock) as mock_post:
        mock_post.side_effect = RequestError("Connection refused")

        try:
            await adapter.complete(LLMRequest(messages=[LLMMessage(role="user", content="Hi")]))
            assert False, "Should have raised LLMError"
        except LLMError as e:
            assert "Connection refused" in str(e)
            assert e.provider == "openai-compatible"


# --- Anthropic adapter tests ---

@pytest.mark.asyncio
async def test_anthropic_adapter_complete_success():
    """Test complete() with a successful Anthropic API response."""
    adapter = AnthropicLLMAdapter(model="claude-3-opus-20240229", api_key="sk-ant-test123")

    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {
        "id": "msg-test123",
        "type": "message",
        "role": "assistant",
        "content": [
            {"type": "text", "text": "Hello from Anthropic!"}
        ],
        "model": "claude-3-opus-20240229",
        "stop_reason": "end_turn",
        "stop_sequence": None,
        "usage": {"input_tokens": 5, "output_tokens": 10},
    }

    with patch.object(adapter._client, "post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        request = LLMRequest(
            messages=[LLMMessage(role="user", content="Hello")],
            model="claude-3-opus-20240229",
        )

        response = await adapter.complete(request)

    assert isinstance(response, LLMResponse)
    assert response.text == "Hello from Anthropic!"
    assert response.model == "claude-3-opus-20240229"
    assert response.provider == "anthropic"
    assert response.finish_reason == "end_turn"


@pytest.mark.asyncio
async def test_anthropic_adapter_complete_http_error_redacts():
    """Test Anthropic HTTP errors have credentials redacted."""
    adapter = AnthropicLLMAdapter(model="claude-3-opus-20240229", api_key="sk-ant-live-test123")

    mock_response = MagicMock()
    from httpx import HTTPStatusError
    exc = HTTPStatusError(
        "Bad Request",
        request=MagicMock(),
        response=mock_response,
    )
    mock_response.raise_for_status.side_effect = exc
    mock_response.text = '{"error": {"message": "api_key=sk-ant-live-test123 is invalid", "type": "invalid_api_key"}}'

    with patch.object(adapter._client, "post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        try:
            await adapter.complete(LLMRequest(messages=[LLMMessage(role="user", content="Hi")]))
            assert False, "Should have raised LLMError"
        except LLMError as e:
            assert "sk-ant-live-test123" not in str(e)
            assert "[redacted]" in str(e)


# --- Gemini adapter tests ---

@pytest.mark.asyncio
async def test_gemini_adapter_complete_success():
    """Test complete() with a successful Gemini API response."""
    adapter = GeminiLLMAdapter(model="gemini-1.5-flash", api_key="AIza-test123")

    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {
        "candidates": [
            {
                "content": {
                    "role": "model",
                    "parts": [{"text": "Hello from Gemini!"}],
                },
                "finishReason": "STOP",
                "safetyRatings": [],
            }
        ],
        "model": "gemini-1.5-flash",
        "usageMetadata": {"promptTokens": 5, "candidateTokens": 10, "totalTokens": 15},
    }

    with patch.object(adapter._client, "post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        request = LLMRequest(
            messages=[LLMMessage(role="user", content="Hello")],
            model="gemini-1.5-flash",
        )

        response = await adapter.complete(request)

    assert isinstance(response, LLMResponse)
    assert response.text == "Hello from Gemini!"
    assert response.model == "gemini-1.5-flash"
    assert response.provider == "gemini"
    assert response.finish_reason == "STOP"


@pytest.mark.asyncio
async def test_gemini_adapter_complete_http_error_redacts():
    """Test Gemini HTTP errors have credentials redacted."""
    adapter = GeminiLLMAdapter(model="gemini-1.5-flash", api_key="AIza-live-test123")

    mock_response = MagicMock()
    from httpx import HTTPStatusError
    exc = HTTPStatusError(
        "Bad Request",
        request=MagicMock(),
        response=mock_response,
    )
    mock_response.raise_for_status.side_effect = exc
    # Use error text with api_key marker (Gemini returns the key in the error)
    mock_response.text = '{"error": {"message": "api_key=AIza-live-test123 is invalid", "code": 400}}'

    with patch.object(adapter._client, "post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        try:
            await adapter.complete(LLMRequest(messages=[LLMMessage(role="user", content="Hi")]))
            assert False, "Should have raised LLMError"
        except LLMError as e:
            assert "AIza-live-test123" not in str(e)
            assert "[redacted]" in str(e)


# --- Ollama adapter tests ---

@pytest.mark.asyncio
async def test_ollama_adapter_complete_success():
    """Test complete() with a successful Ollama API response."""
    adapter = OllamaLLMAdapter(model="llama3.2")

    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_response.json.return_value = {
        "model": "llama3.2",
        "message": {
            "role": "assistant",
            "content": "Hello from Ollama!",
        },
        "done": True,
        "done_reason": "stop",
        "context": [1, 2, 3, 4, 5],
    }

    with patch.object(adapter._client, "post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        request = LLMRequest(
            messages=[LLMMessage(role="user", content="Hello")],
            model="llama3.2",
        )

        response = await adapter.complete(request)

    assert isinstance(response, LLMResponse)
    assert response.text == "Hello from Ollama!"
    assert response.model == "llama3.2"
    assert response.provider == "ollama"
    assert response.finish_reason == "stop"


@pytest.mark.asyncio
async def test_ollama_adapter_complete_http_error_redacts():
    """Test Ollama HTTP errors have credentials redacted."""
    adapter = OllamaLLMAdapter(model="llama3.2", api_key="sk-test123")

    mock_response = MagicMock()
    from httpx import HTTPStatusError
    exc = HTTPStatusError(
        "Bad Request",
        request=MagicMock(),
        response=mock_response,
    )
    mock_response.raise_for_status.side_effect = exc
    mock_response.text = '{"error": {"message": "api_key=sk-test123 is invalid", "error": {"message": "invalid_key"}}}'

    with patch.object(adapter._client, "post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        try:
            await adapter.complete(LLMRequest(messages=[LLMMessage(role="user", content="Hi")]))
            assert False, "Should have raised LLMError"
        except LLMError as e:
            assert "sk-test123" not in str(e)
            assert "[redacted]" in str(e)
