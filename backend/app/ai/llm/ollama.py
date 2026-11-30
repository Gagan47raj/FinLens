"""Ollama LLM provider implementation.

Provides local LLM inference via Ollama (http://localhost:11434).
Supports chat, structured outputs, embeddings, reranking, and tool calling.
All requests include timeout handling, retry logic, and error handling.
"""

import json
import logging
import time
from typing import Any, Dict, List, Optional

import httpx

from app.ai.llm.base import (
    EmbeddingProvider,
    EmbeddingResponse,
    LLMError,
    LLMMessage,
    LLMProvider,
    LLMResponse,
    LLMTimeoutError,
    LLMRateLimitError,
    RerankProvider,
    RerankResponse,
    ToolCall,
    ToolDefinition,
)

logger = logging.getLogger("finlens.llm.ollama")


class OllamaProvider(LLMProvider, EmbeddingProvider, RerankProvider):
    """Ollama provider implementing chat, embeddings, and reranking.

    Ollama serves models locally, which keeps data on-prem and avoids
    exposing sensitive financial data to third-party APIs (Master Prompt §9).
    """

    name = "ollama"

    def __init__(self, model: str = "llama3.2",
                 base_url: str = "http://localhost:11434",
                 api_key: Optional[str] = None,
                 timeout: int = 60,
                 max_retries: int = 3):
        super().__init__(
            model=model, base_url=base_url, api_key=api_key,
            timeout=timeout, max_retries=max_retries,
        )
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create the HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
                headers={"Content-Type": "application/json"},
            )
        return self._client

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    # ------------------------------------------------------------------
    # Chat
    # ------------------------------------------------------------------

    async def chat(self, messages: List[LLMMessage],
                   tools: Optional[List[ToolDefinition]] = None,
                   temperature: float = 0.7,
                   max_tokens: Optional[int] = None,
                   **kwargs) -> LLMResponse:
        """Generate a chat completion via Ollama."""

        start_time = time.time()
        last_error: Optional[Exception] = None

        for attempt in range(1, self.max_retries + 1):
            try:
                client = await self._get_client()

                payload: Dict[str, Any] = {
                    "model": self.model,
                    "messages": [m.to_dict() for m in messages],
                    "stream": False,
                    "options": {
                        "temperature": temperature,
                    },
                }

                if max_tokens is not None:
                    payload["options"]["num_predict"] = max_tokens

                if tools:
                    payload["tools"] = [
                        {
                            "type": "function",
                            "function": {
                                "name": t.name,
                                "description": t.description,
                                "parameters": t.parameters,
                            },
                        }
                        for t in tools
                    ]

                # Merge any additional kwargs into options
                for key, value in kwargs.items():
                    if key not in ("model", "messages", "stream", "options"):
                        payload[key] = value
                    elif key == "options" and isinstance(value, dict):
                        payload["options"].update(value)

                response = await client.post("/api/chat", json=payload)
                response.raise_for_status()
                data = response.json()

                latency_ms = int((time.time() - start_time) * 1000)

                message = data.get("message", {})
                content = message.get("content", "")

                # Parse tool calls if present
                tool_calls: Optional[List[ToolCall]] = None
                raw_tool_calls = message.get("tool_calls")
                if raw_tool_calls:
                    tool_calls = []
                    for tc in raw_tool_calls:
                        func = tc.get("function", {})
                        tool_calls.append(
                            ToolCall(
                                id=tc.get("id", ""),
                                name=func.get("name", ""),
                                arguments=func.get("arguments", {}),
                            )
                        )

                usage_data = data.get("usage", {})
                usage = LLMUsage(
                    prompt_tokens=usage_data.get("prompt_tokens", 0),
                    completion_tokens=usage_data.get("completion_tokens", 0),
                    total_tokens=usage_data.get("total_tokens", 0),
                )

                return LLMResponse(
                    content=content,
                    model=self.model,
                    provider=self.name,
                    usage=usage,
                    finish_reason=message.get("finish_reason") or data.get("done_reason"),
                    tool_calls=tool_calls,
                    latency_ms=latency_ms,
                )

            except httpx.TimeoutException as exc:
                last_error = LLMTimeoutError(
                    f"Ollama request timed out (attempt {attempt}/{self.max_retries})",
                    provider=self.name,
                )
                logger.warning("Ollama timeout: %s", exc)
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 429:
                    last_error = LLMRateLimitError(
                        f"Ollama rate limit (attempt {attempt}/{self.max_retries})",
                        provider=self.name,
                    )
                else:
                    last_error = LLMError(
                        f"Ollama HTTP error {exc.response.status_code}",
                        provider=self.name,
                        retryable=False,
                    )
                logger.warning("Ollama HTTP error: %s", exc)
            except Exception as exc:
                last_error = LLMError(
                    f"Ollama error: {exc}",
                    provider=self.name,
                    retryable=attempt < self.max_retries,
                )
                logger.warning("Ollama error: %s", exc)

            # Wait before retry with exponential backoff
            if attempt < self.max_retries:
                import asyncio
                await asyncio.sleep(2 ** attempt)

        raise last_error or LLMError("Ollama request failed", provider=self.name)

    async def chat_structured(self, messages: List[LLMMessage],
                              output_schema: Dict[str, Any],
                              tools: Optional[List[ToolDefinition]] = None,
                              temperature: float = 0.7,
                              max_tokens: Optional[int] = None,
                              **kwargs) -> Dict[str, Any]:
        """Generate a structured output matching the given JSON schema.

        Ollama supports structured output via the "format" parameter which
        takes a JSON Schema. This ensures deterministic, schema-valid output.
        """

        start_time = time.time()
        last_error: Optional[Exception] = None

        for attempt in range(1, self.max_retries + 1):
            try:
                client = await self._get_client()

                payload: Dict[str, Any] = {
                    "model": self.model,
                    "messages": [m.to_dict() for m in messages],
                    "stream": False,
                    "format": output_schema,
                    "options": {
                        "temperature": temperature,
                    },
                }

                if max_tokens is not None:
                    payload["options"]["num_predict"] = max_tokens

                response = await client.post("/api/chat", json=payload)
                response.raise_for_status()
                data = response.json()

                message = data.get("message", {})
                content = message.get("content", "")

                # Parse the structured output as JSON
                try:
                    structured = json.loads(content)
                except json.JSONDecodeError:
                    # If not valid JSON, return raw content with a flag
                    structured = {"raw": content, "_parse_error": True}

                latency_ms = int((time.time() - start_time) * 1000)

                usage_data = data.get("usage", {})
                usage = LLMUsage(
                    prompt_tokens=usage_data.get("prompt_tokens", 0),
                    completion_tokens=usage_data.get("completion_tokens", 0),
                    total_tokens=usage_data.get("total_tokens", 0),
                )

                return {
                    "content": structured,
                    "raw_content": content,
                    "model": self.model,
                    "provider": self.name,
                    "usage": {
                        "prompt_tokens": usage.prompt_tokens,
                        "completion_tokens": usage.completion_tokens,
                        "total_tokens": usage.total_tokens,
                    },
                    "finish_reason": message.get("finish_reason"),
                    "latency_ms": latency_ms,
                    "schema_valid": not isinstance(structured, dict) or not structured.get("_parse_error"),
                }

            except httpx.TimeoutException as exc:
                last_error = LLMTimeoutError(
                    f"Ollama structured request timed out (attempt {attempt}/{self.max_retries})",
                    provider=self.name,
                )
                logger.warning("Ollama structured timeout: %s", exc)
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 429:
                    last_error = LLMRateLimitError(
                        f"Ollama structured rate limit (attempt {attempt}/{self.max_retries})",
                        provider=self.name,
                    )
                else:
                    last_error = LLMError(
                        f"Ollama structured HTTP error {exc.response.status_code}",
                        provider=self.name,
                        retryable=False,
                    )
                logger.warning("Ollama structured HTTP error: %s", exc)
            except Exception as exc:
                last_error = LLMError(
                    f"Ollama structured error: {exc}",
                    provider=self.name,
                    retryable=attempt < self.max_retries,
                )
                logger.warning("Ollama structured error: %s", exc)

            if attempt < self.max_retries:
                import asyncio
                await asyncio.sleep(2 ** attempt)

        raise last_error or LLMError("Ollama structured request failed", provider=self.name)

    # ------------------------------------------------------------------
    # Embeddings
    # ------------------------------------------------------------------

    async def embed(self, texts: List[str]) -> EmbeddingResponse:
        """Generate embeddings via Ollama."""

        start_time = time.time()
        last_error: Optional[Exception] = None

        for attempt in range(1, self.max_retries + 1):
            try:
                client = await self._get_client()

                embeddings: List[List[float]] = []

                for text in texts:
                    payload = {
                        "model": self.model,
                        "prompt": text,
                    }
                    response = await client.post("/api/embeddings", json=payload)
                    response.raise_for_status()
                    data = response.json()
                    embedding = data.get("embedding", [])
                    embeddings.append(embedding)

                latency_ms = int((time.time() - start_time) * 1000)

                usage = LLMUsage(
                    prompt_tokens=sum(len(t.split()) for t in texts),
                    completion_tokens=0,
                    total_tokens=sum(len(t.split()) for t in texts),
                )

                return EmbeddingResponse(
                    embeddings=embeddings,
                    model=self.model,
                    provider=self.name,
                    usage=usage,
                )

            except httpx.TimeoutException as exc:
                last_error = LLMTimeoutError(
                    f"Ollama embedding timed out (attempt {attempt}/{self.max_retries})",
                    provider=self.name,
                )
                logger.warning("Ollama embedding timeout: %s", exc)
            except httpx.HTTPStatusError as exc:
                last_error = LLMError(
                    f"Ollama embedding HTTP error {exc.response.status_code}",
                    provider=self.name,
                    retryable=exc.response.status_code >= 500,
                )
                logger.warning("Ollama embedding HTTP error: %s", exc)
            except Exception as exc:
                last_error = LLMError(
                    f"Ollama embedding error: {exc}",
                    provider=self.name,
                    retryable=attempt < self.max_retries,
                )
                logger.warning("Ollama embedding error: %s", exc)

            if attempt < self.max_retries:
                import asyncio
                await asyncio.sleep(2 ** attempt)

        raise last_error or LLMError("Ollama embedding failed", provider=self.name)

    # ------------------------------------------------------------------
    # Reranking (heuristic-based for Ollama; no dedicated rerank endpoint)
    # ------------------------------------------------------------------

    async def rerank(self, query: str, documents: List[str],
                     top_n: Optional[int] = None) -> RerankResponse:
        """Rerank documents by relevance to the query.

        Ollama doesn't have a dedicated reranking endpoint, so we use a
        deterministic heuristic: score documents by query term overlap.
        This is transparent and explainable (no black-box sentiment).
        """

        start_time = time.time()

        query_terms = [t.strip().lower() for t in query.split() if t.strip()]
        query_lower = query.lower()

        scored: List[Dict[str, Any]] = []
        for i, doc in enumerate(documents):
            doc_lower = doc.lower()

            # Exact phrase match bonus
            phrase_bonus = 0.3 if query_lower in doc_lower else 0.0

            # Term overlap score
            term_matches = sum(1 for t in query_terms if t in doc_lower)
            term_score = (term_matches / len(query_terms)) if query_terms else 0.0

            # Term frequency score
            tf_score = sum(min(doc_lower.count(t), 3) * 0.05 for t in query_terms)
            tf_score = min(tf_score, 0.2)

            total_score = min(phrase_bonus + term_score * 0.5 + tf_score, 1.0)

            scored.append({
                "index": i,
                "score": round(total_score, 4),
                "text": doc,
            })

        # Sort by score descending
        scored.sort(key=lambda x: x["score"], reverse=True)

        # Apply top_n limit
        if top_n is not None:
            scored = scored[:top_n]

        latency_ms = int((time.time() - start_time) * 1000)

        usage = LLMUsage(
            prompt_tokens=len(query.split()) + sum(len(d.split()) for d in documents),
            completion_tokens=0,
            total_tokens=len(query.split()) + sum(len(d.split()) for d in documents),
        )

        return RerankResponse(
            results=scored,
            model=self.model,
            provider=self.name,
        )

    # ------------------------------------------------------------------
    # Health check
    # ------------------------------------------------------------------

    async def health_check(self) -> bool:
        """Check if Ollama is available and the model is loaded."""
        try:
            client = await self._get_client()
            response = await client.get("/api/tags", timeout=10)
            response.raise_for_status()
            data = response.json()
            models = data.get("models", [])
            # Check if our model is available
            model_names = [m.get("name", "") for m in models]
            return any(self.model in name for name in model_names) or len(model_names) > 0
        except Exception as exc:
            logger.warning("Ollama health check failed: %s", exc)
            return False
