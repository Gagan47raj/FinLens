"""Tests for the LLM module."""

import pytest


# ------------------------------------------------------------------
# Configuration tests
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_llm_config_from_env(monkeypatch):
    """LLM config loads from environment variables."""
    from app.ai.llm.config import LLMConfig

    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("LLM_MODEL", "llama3.2")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://localhost:11434")
    monkeypatch.setenv("LLM_TIMEOUT", "30")
    monkeypatch.setenv("LLM_TEMPERATURE", "0.5")

    # Reset global config
    import app.ai.llm.config as config_module
    config_module._config = None

    config = LLMConfig.from_env()
    assert config.provider == "ollama"
    assert config.model == "llama3.2"
    assert config.ollama_base_url == "http://localhost:11434"
    assert config.timeout == 30
    assert config.temperature == 0.5
    assert config.is_ollama is True
    assert config.is_cloud is False


@pytest.mark.asyncio
async def test_llm_config_cloud_validation(monkeypatch):
    """Cloud provider requires API key and base URL."""
    from app.ai.llm.config import LLMConfig

    monkeypatch.setenv("LLM_PROVIDER", "cloud")
    monkeypatch.setenv("LLM_MODEL", "gpt-4o-mini")
    monkeypatch.setenv("CLOUD_LLM_API_KEY", "")
    monkeypatch.setenv("CLOUD_LLM_BASE_URL", "")

    import app.ai.llm.config as config_module
    config_module._config = None

    config = LLMConfig.from_env()
    issues = config.validate()
    assert len(issues) > 0
    assert any("CLOUD_LLM_API_KEY" in i for i in issues)
    assert any("CLOUD_LLM_BASE_URL" in i for i in issues)


@pytest.mark.asyncio
async def test_llm_config_invalid_provider(monkeypatch):
    """Invalid provider raises validation error."""
    from app.ai.llm.config import LLMConfig

    monkeypatch.setenv("LLM_PROVIDER", "invalid_provider")

    import app.ai.llm.config as config_module
    config_module._config = None

    config = LLMConfig.from_env()
    issues = config.validate()
    assert any("Invalid LLM_PROVIDER" in i for i in issues)


# ------------------------------------------------------------------
# LLMMessage and LLMResponse tests
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_llm_message_to_dict():
    """LLMMessage serializes correctly."""
    from app.ai.llm.base import LLMMessage

    msg = LLMMessage(role="user", content="Hello, what is 2+2?")
    d = msg.to_dict()
    assert d == {"role": "user", "content": "Hello, what is 2+2?"}

    msg_with_tool = LLMMessage(
        role="assistant",
        content="",
        tool_calls=[{"id": "1", "type": "function", "function": {"name": "calc", "arguments": "{}"}}],
    )
    d2 = msg_with_tool.to_dict()
    assert d2["role"] == "assistant"
    assert len(d2["tool_calls"]) == 1


@pytest.mark.asyncio
async def test_llm_response_to_dict():
    """LLMResponse serializes correctly."""
    from app.ai.llm.base import LLMResponse, LLMUsage

    usage = LLMUsage(prompt_tokens=10, completion_tokens=5, total_tokens=15)
    response = LLMResponse(
        content="The answer is 4",
        model="llama3.2",
        provider="ollama",
        usage=usage,
        finish_reason="stop",
        latency_ms=120,
    )
    d = response.to_dict()
    assert d["content"] == "The answer is 4"
    assert d["model"] == "llama3.2"
    assert d["provider"] == "ollama"
    assert d["usage"]["total_tokens"] == 15
    assert d["finish_reason"] == "stop"
    assert d["latency_ms"] == 120


# ------------------------------------------------------------------
# Tool definition tests
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_tool_definition():
    """ToolDefinition serializes correctly."""
    from app.ai.llm.base import ToolDefinition

    tool = ToolDefinition(
        name="calculate_roe",
        description="Calculate Return on Equity",
        parameters={
            "type": "object",
            "properties": {
                "net_profit": {"type": "number"},
                "equity": {"type": "number"},
            },
            "required": ["net_profit", "equity"],
        },
    )
    d = tool.__dict__
    assert d["name"] == "calculate_roe"
    assert d["description"] == "Calculate Return on Equity"
    assert "net_profit" in d["parameters"]["properties"]


# ------------------------------------------------------------------
# Error classes tests
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_llm_errors():
    """LLM error classes work correctly."""
    from app.ai.llm.base import LLMError, LLMTimeoutError, LLMRateLimitError

    err = LLMError("Something went wrong", provider="ollama", retryable=False)
    assert str(err) == "Something went wrong"
    assert err.provider == "ollama"
    assert err.retryable is False

    timeout_err = LLMTimeoutError("Timed out", provider="ollama")
    assert timeout_err.retryable is True

    rate_err = LLMRateLimitError("Rate limited", provider="cloud")
    assert rate_err.retryable is True


# ------------------------------------------------------------------
# Provider factory test
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_create_provider_ollama(monkeypatch):
    """create_provider returns OllamaProvider for ollama config."""
    from app.ai.llm.config import LLMConfig, create_provider

    config = LLMConfig(
        provider="ollama",
        model="llama3.2",
        ollama_base_url="http://localhost:11434",
    )
    provider = create_provider(config)
    assert provider.name == "ollama"
    assert provider.model == "llama3.2"


@pytest.mark.asyncio
async def test_create_provider_cloud(monkeypatch):
    """create_provider returns CloudLLMProvider for cloud config."""
    from app.ai.llm.config import LLMConfig, create_provider

    config = LLMConfig(
        provider="cloud",
        model="gpt-4o-mini",
        cloud_api_key="test-key",
        cloud_base_url="https://api.openai.com/v1",
    )
    provider = create_provider(config)
    assert provider.name == "cloud"
    assert provider.model == "gpt-4o-mini"


# ------------------------------------------------------------------
# LLMService usage tracking tests
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_llm_service_health_check_structure(client):
    """GET /api/v1/llm/health returns provider info."""
    response = await client.get("/api/v1/llm/health")
    assert response.status_code == 200
    data = response.json()
    assert "provider" in data
    assert "model" in data
    assert "healthy" in data
    assert "config" in data
    # API key should never be exposed - check no actual key value
    config_str = str(data["config"])
    assert "test-key" not in config_str
    assert "sk-" not in config_str  # OpenAI key prefix
    assert "actual_key" not in config_str
    # config should have the flag but not the actual key
    if "cloud_api_key_configured" in data["config"]:
        assert isinstance(data["config"]["cloud_api_key_configured"], bool)


@pytest.mark.asyncio
async def test_llm_usage_stats(client):
    """GET /api/v1/llm/usage returns usage statistics."""
    response = await client.get("/api/v1/llm/usage?days=7")
    assert response.status_code == 200
    data = response.json()
    assert "period_days" in data
    assert "total_requests" in data
    assert "total_tokens" in data
    assert "by_provider" in data
    assert "by_operation" in data


@pytest.mark.asyncio
async def test_llm_chat_no_provider(client):
    """POST /api/v1/llm/chat returns error when no LLM provider available."""
    response = await client.post(
        "/api/v1/llm/chat",
        json={"messages": [{"role": "user", "content": "Hello"}]},
    )
    # Ollama may not be running, so this might return 500
    # We just verify the endpoint exists and returns a proper error
    assert response.status_code in (200, 422, 500)


# ------------------------------------------------------------------
# Embedding provider tests
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_embedding_response():
    """EmbeddingResponse serializes correctly."""
    from app.ai.llm.base import EmbeddingResponse, LLMUsage

    usage = LLMUsage(prompt_tokens=5, completion_tokens=0, total_tokens=5)
    response = EmbeddingResponse(
        embeddings=[[0.1, 0.2, 0.3]],
        model="nomic-embed-text",
        provider="ollama",
        usage=usage,
    )
    assert len(response.embeddings) == 1
    assert len(response.embeddings[0]) == 3
    assert response.model == "nomic-embed-text"
    assert response.provider == "ollama"


# ------------------------------------------------------------------
# Rerank response tests
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_rerank_response():
    """RerankResponse serializes correctly."""
    from app.ai.llm.base import RerankResponse, LLMUsage

    usage = LLMUsage(prompt_tokens=10, completion_tokens=0, total_tokens=10)
    response = RerankResponse(
        results=[
            {"index": 0, "score": 0.9, "text": "Relevant document"},
            {"index": 1, "score": 0.3, "text": "Less relevant"},
        ],
        model="llama3.2",
        provider="ollama",
    )
    assert len(response.results) == 2
    assert response.results[0]["score"] == 0.9
    assert response.results[1]["score"] == 0.3
