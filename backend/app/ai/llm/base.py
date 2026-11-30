"""LLM provider base interfaces.

Defines the abstract contracts for chat, structured outputs, embeddings,
reranking, and tool calling. All providers implement these interfaces so the
application can switch between local (Ollama) and cloud models without
modifying core business logic (Master Prompt §9).
"""

import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class LLMMessage:
    """A message in a conversation."""

    role: str  # "system", "user", "assistant", "tool"
    content: str
    tool_calls: Optional[List[Dict[str, Any]]] = None
    name: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        result = {"role": self.role, "content": self.content}
        if self.tool_calls is not None:
            result["tool_calls"] = self.tool_calls
        if self.name is not None:
            result["name"] = self.name
        return result


@dataclass
class LLMUsage:
    """Token usage statistics for an LLM call."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0

    @property
    def cost_estimate(self) -> float:
        """Estimated cost in USD (placeholder — override per provider)."""
        return 0.0


@dataclass
class ToolCall:
    """A tool call requested by the LLM."""

    id: str
    name: str
    arguments: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": "function",
            "function": {"name": self.name, "arguments": self.arguments},
        }


@dataclass
class ToolDefinition:
    """Definition of a tool the LLM can call."""

    name: str
    description: str
    parameters: Dict[str, Any]  # JSON Schema


@dataclass
class LLMResponse:
    """Response from an LLM provider."""

    content: str
    model: str
    provider: str
    usage: LLMUsage
    finish_reason: Optional[str] = None
    tool_calls: Optional[List[ToolCall]] = None
    latency_ms: Optional[int] = None
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "model": self.model,
            "provider": self.provider,
            "usage": {
                "prompt_tokens": self.usage.prompt_tokens,
                "completion_tokens": self.usage.completion_tokens,
                "total_tokens": self.usage.total_tokens,
            },
            "finish_reason": self.finish_reason,
            "tool_calls": [tc.to_dict() if hasattr(tc, 'to_dict') else tc for tc in (self.tool_calls or [])],
            "latency_ms": self.latency_ms,
            "request_id": self.request_id,
        }


@dataclass
class EmbeddingResponse:
    """Response from an embedding provider."""

    embeddings: List[List[float]]
    model: str
    provider: str
    usage: LLMUsage


@dataclass
class RerankResponse:
    """Response from a reranking provider."""

    results: List[Dict[str, Any]]  # {"index": int, "score": float, "text": str}
    model: str
    provider: str


class LLMError(Exception):
    """Base LLM error."""

    def __init__(self, message: str, provider: str = "", retryable: bool = False):
        super().__init__(message)
        self.provider = provider
        self.retryable = retryable


class LLMTimeoutError(LLMError):
    """LLM request timed out."""

    def __init__(self, message: str = "Request timed out", provider: str = ""):
        super().__init__(message, provider=provider, retryable=True)


class LLMRateLimitError(LLMError):
    """LLM rate limit exceeded."""

    def __init__(self, message: str = "Rate limit exceeded", provider: str = ""):
        super().__init__(message, provider=provider, retryable=True)


class LLMProvider(ABC):
    """Abstract base class for LLM chat providers.

    All providers implement chat, structured output, and tool calling.
    """

    def __init__(self, model: str, base_url: Optional[str] = None,
                 api_key: Optional[str] = None, timeout: int = 60,
                 max_retries: int = 3):
        self.model = model
        self.base_url = base_url
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name (e.g. 'ollama', 'cloud')."""

    @abstractmethod
    async def chat(self, messages: List[LLMMessage],
                   tools: Optional[List[ToolDefinition]] = None,
                   temperature: float = 0.7,
                   max_tokens: Optional[int] = None,
                   **kwargs) -> LLMResponse:
        """Generate a chat completion."""

    @abstractmethod
    async def chat_structured(self, messages: List[LLMMessage],
                              output_schema: Dict[str, Any],
                              tools: Optional[List[ToolDefinition]] = None,
                              temperature: float = 0.7,
                              max_tokens: Optional[int] = None,
                              **kwargs) -> Dict[str, Any]:
        """Generate a structured output matching the given JSON schema."""

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the provider is available."""


class EmbeddingProvider(ABC):
    """Abstract base class for embedding providers."""

    def __init__(self, model: str, base_url: Optional[str] = None,
                 api_key: Optional[str] = None, timeout: int = 60):
        self.model = model
        self.base_url = base_url
        self.api_key = api_key
        self.timeout = timeout

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name."""

    @abstractmethod
    async def embed(self, texts: List[str]) -> EmbeddingResponse:
        """Generate embeddings for a list of texts."""

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the provider is available."""


class RerankProvider(ABC):
    """Abstract base class for reranking providers."""

    def __init__(self, model: str, base_url: Optional[str] = None,
                 api_key: Optional[str] = None, timeout: int = 60):
        self.model = model
        self.base_url = base_url
        self.api_key = api_key
        self.timeout = timeout

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name."""

    @abstractmethod
    async def rerank(self, query: str, documents: List[str],
                     top_n: Optional[int] = None) -> RerankResponse:
        """Rerank documents by relevance to the query."""

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the provider is available."""
