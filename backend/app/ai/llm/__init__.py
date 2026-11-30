"""LLM provider abstraction package."""

from app.ai.llm.base import (
    LLMProvider,
    LLMMessage,
    LLMResponse,
    LLMUsage,
    LLMError,
    LLMTimeoutError,
    LLMRateLimitError,
    EmbeddingProvider,
    EmbeddingResponse,
    RerankProvider,
    RerankResponse,
    ToolDefinition,
    ToolCall,
)

from app.ai.llm.ollama import OllamaProvider
from app.ai.llm.config import LLMConfig, get_llm_config, create_provider

__all__ = [
    "LLMProvider",
    "LLMMessage",
    "LLMResponse",
    "LLMUsage",
    "LLMError",
    "LLMTimeoutError",
    "LLMRateLimitError",
    "EmbeddingProvider",
    "EmbeddingResponse",
    "RerankProvider",
    "RerankResponse",
    "ToolDefinition",
    "ToolCall",
    "OllamaProvider",
    "LLMConfig",
    "get_llm_config",
    "create_provider",
]
