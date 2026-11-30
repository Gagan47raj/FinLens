"""Cloud LLM provider adapter.

Supports cloud-based LLM providers (e.g., OpenAI-compatible APIs).
Only used when explicitly configured via LLM_PROVIDER=cloud (Master Prompt §9).
Never silently switches to cloud without configuration or authorization.
API keys are never logged and never exposed to the frontend.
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

logger = logging.getLogger("finlens.llm.cloud")


class CloudLLMProvider(LLMProvider, EmbeddingProvider, RerankProvider):
    """Cloud LLM provider adapter (OpenAI-compatible API).

    Only active when LLM_PROVIDER=cloud is explicitly set in configuration.
    API keys are read from environment variables and never logged.
    """

    name = "cloud"

    def __init__(self, model: str = "gpt-4o-mini",
                 base_url: Optional[str] = None,
                 api_key: Optional[str] = None,
                 timeout: int = 60,
                 max_retries: int = 3):
        super().__init__(
            model=model, base_url=base_url or "https://api.openai.com/v1",
            api_key=api_key, timeout=timeout, max_retries=max_retries,
        )
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create the HTTP client with auth headers."""
        if self._client is None or self._client.is_closed:
            headers: Dict[str, str] = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
                headers=headers,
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
        """Generate a chat completion via cloud provider."""

        start_time = time.time()
        last_error: Optional[Exception] = None

        for attempt in range(1, self.max_retries + 1):
            try:
                client = await self._get_client()

                payload: Dict[str, Any] = {
                    "model": self.model,
                    "messages": [m.to_dict() for m in messages],
                    "temperature": temperature,
                    "stream": False,
                }

                if max_tokens is not None:
                    payload["max_tokens"] = max_tokens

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

                # Merge additional kwargs
                for key, value in kwargs.items():
                    payload[key] = value

                response = await client.post("/chat/completions", json=payload)
                response.raise_for_status()
                data = response.json()

                latency_ms = int((time.time() - start_time) * 1000)

                choice = data.get("choices", [{}])[0]
                message = choice.get("message", {})
                content = message.get("content", "")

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
                    finish_reason=choice.get("finish_reason"),
                    tool_calls=tool_calls,
                    latency_ms=latency_ms,
                )

            except httpx.TimeoutException as exc:
                last_error = LLMTimeoutError(
                    f"Cloud LLM timeout (attempt {attempt}/{self.max_retries})",
                    provider=self.name,
                )
                logger.warning("Cloud LLM timeout: %s", exc)
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 429:
                    last_error = LLMRateLimitError(
                        f"Cloud LLM rate limit (attempt {attempt}/{self.max_retries})",
                        provider=self.name,
                    )
                elif exc.response.status_code == 401:
                    last_error = LLMError(
                        "Cloud LLM authentication failed — check CLOUD_LLM_API_KEY",
                        provider=self.name,
                        retryable=False,
                    )
                else:
                    last_error = LLMError(
                        f"Cloud LLM HTTP error {exc.response.status_code}",
                        provider=self.name,
                        retryable=exc.response.status_code >= 500,
                    )
                logger.warning("Cloud LLM HTTP error: %s", exc)
            except Exception as exc:
                last_error = LLMError(
                    f"Cloud LLM error: {exc}",
                    provider=self.name,
                    retryable=attempt < self.max_retries,
                )
                logger.warning("Cloud LLM error: %s", exc)

            if attempt < self.max_retries:
                import asyncio
                await asyncio.sleep(2 ** attempt)

        raise last_error or LLMError("Cloud LLM request failed", provider=self.name)

    async def chat_structured(self, messages: List[LLMMessage],
                              output_schema: Dict[str, Any],
                              tools: Optional[List[ToolDefinition]] = None,
                              temperature: float = 0.7,
                              max_tokens: Optional[int] = None,
                              **kwargs) -> Dict[str, Any]:
        """Generate structured output via cloud provider.

        Uses the "response_format" parameter with JSON schema for providers
        that support it (e.g., OpenAI). Falls back to prompting the model
        to output JSON and parsing the result.
        """

        start_time = time.time()
        last_error: Optional[Exception] = None

        for attempt in range(1, self.max_retries + 1):
            try:
                client = await self._get_client()

                # Add schema instruction to system message
                schema_instruction = (
                    f"\n\nRespond ONLY with valid JSON matching this schema: "
                    f"{json.dumps(output_schema)}"
                )
                augmented_messages = list(messages)
                if augmented_messages and augmented_messages[-1].role == "user":
                    augmented_messages[-1] = LLMMessage(
                        role="user",
                        content=augmented_messages[-1].content + schema_instruction,
                    )
                else:
                    augmented_messages.append(
                        LLMMessage(role="user", content=schema_instruction)
                    )

                payload: Dict[str, Any] = {
                    "model": self.model,
                    "messages": [m.to_dict() for m in augmented_messages],
                    "temperature": temperature,
                    "stream": False,
                }

                if max_tokens is not None:
                    payload["max_tokens"] = max_tokens

                # Try structured output format if supported
                payload["response_format"] = {"type": "json_object"}

                response = await client.post("/chat/completions", json=payload)
                response.raise_for_status()
                data = response.json()

                choice = data.get("choices", [{}])[0]
                message = choice.get("message", {})
                content = message.get("content", "")

                # Parse the structured output
                try:
                    structured = json.loads(content)
                    parse_ok = True
                except json.JSONDecodeError:
                    structured = {"raw": content, "_parse_error": True}
                    parse_ok = False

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
                    "finish_reason": choice.get("finish_reason"),
                    "latency_ms": latency_ms,
                    "schema_valid": parse_ok,
                }

            except httpx.TimeoutException as exc:
                last_error = LLMTimeoutError(
                    f"Cloud LLM structured timeout (attempt {attempt}/{self.max_retries})",
                    provider=self.name,
                )
                logger.warning("Cloud LLM structured timeout: %s", exc)
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 429:
                    last_error = LLMRateLimitError(
                        f"Cloud LLM structured rate limit (attempt {attempt}/{self.max_retries})",
                        provider=self.name,
                    )
                else:
                    last_error = LLMError(
                        f"Cloud LLM structured HTTP error {exc.response.status_code}",
                        provider=self.name,
                        retryable=exc.response.status_code >= 500,
                    )
                logger.warning("Cloud LLM structured HTTP error: %s", exc)
            except Exception as exc:
                last_error = LLMError(
                    f"Cloud LLM structured error: {exc}",
                    provider=self.name,
                    retryable=attempt < self.max_retries,
                )
                logger.warning("Cloud LLM structured error: %s", exc)

            if attempt < self.max_retries:
                import asyncio
                await asyncio.sleep(2 ** attempt)

        raise last_error or LLMError("Cloud LLM structured request failed", provider=self.name)

    # ------------------------------------------------------------------
    # Embeddings
    # ------------------------------------------------------------------

    async def embed(self, texts: List[str]) -> EmbeddingResponse:
        """Generate embeddings via cloud provider."""

        start_time = time.time()
        last_error: Optional[Exception] = None

        for attempt in range(1, self.max_retries + 1):
            try:
                client = await self._get_client()

                payload: Dict[str, Any] = {
                    "model": self.model,
                    "input": texts,
                }

                response = await client.post("/embeddings", json=payload)
                response.raise_for_status()
                data = response.json()

                embeddings: List[List[float]] = []
                for item in data.get("data", []):
                    embeddings.append(item.get("embedding", []))

                latency_ms = int((time.time() - start_time) * 1000)

                usage_data = data.get("usage", {})
                usage = LLMUsage(
                    prompt_tokens=usage_data.get("prompt_tokens", 0),
                    completion_tokens=0,
                    total_tokens=usage_data.get("total_tokens", 0),
                )

                return EmbeddingResponse(
                    embeddings=embeddings,
                    model=self.model,
                    provider=self.name,
                    usage=usage,
                )

            except httpx.TimeoutException as exc:
                last_error = LLMTimeoutError(
                    f"Cloud LLM embedding timed out (attempt {attempt}/{self.max_retries})",
                    provider=self.name,
                )
                logger.warning("Cloud LLM embedding timeout: %s", exc)
            except httpx.HTTPStatusError as exc:
                last_error = LLMError(
                    f"Cloud LLM embedding HTTP error {exc.response.status_code}",
                    provider=self.name,
                    retryable=exc.response.status_code >= 500,
                )
                logger.warning("Cloud LLM embedding HTTP error: %s", exc)
            except Exception as exc:
                last_error = LLMError(
                    f"Cloud LLM embedding error: {exc}",
                    provider=self.name,
                    retryable=attempt < self.max_retries,
                )
                logger.warning("Cloud LLM embedding error: %s", exc)

            if attempt < self.max_retries:
                import asyncio
                await asyncio.sleep(2 ** attempt)

        raise last_error or LLMError("Cloud LLM embedding failed", provider=self.name)

    # ------------------------------------------------------------------
    # Reranking (heuristic for cloud provider without dedicated rerank API)
    # ------------------------------------------------------------------

    async def rerank(self, query: str, documents: List[str],
                     top_n: Optional[int] = None) -> RerankResponse:
        """Rerank documents by relevance using deterministic heuristics."""

        start_time = time.time()

        query_terms = [t.strip().lower() for t in query.split() if t.strip()]
        query_lower = query.lower()

        scored: List[Dict[str, Any]] = []
        for i, doc in enumerate(documents):
            doc_lower = doc.lower()

            phrase_bonus = 0.3 if query_lower in doc_lower else 0.0
            term_matches = sum(1 for t in query_terms if t in doc_lower)
            term_score = (term_matches / len(query_terms)) if query_terms else 0.0
            tf_score = sum(min(doc_lower.count(t), 3) * 0.05 for t in query_terms)
            tf_score = min(tf_score, 0.2)

            total_score = min(phrase_bonus + term_score * 0.5 + tf_score, 1.0)

            scored.append({
                "index": i,
                "score": round(total_score, 4),
                "text": doc,
            })

        scored.sort(key=lambda x: x["score"], reverse=True)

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
        """Check if the cloud provider is available."""
        if not self.api_key:
            logger.warning("Cloud LLM health check: no API key configured")
            return False
        try:
            client = await self._get_client()
            response = await client.get("/models", timeout=10)
            return response.status_code == 200
        except Exception as exc:
            logger.warning("Cloud LLM health check failed: %s", exc)
            return False
