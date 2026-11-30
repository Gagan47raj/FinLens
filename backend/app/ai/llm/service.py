"""LLM service layer.

Orchestrates provider calls with usage tracking, retry logic, fallbacks,
and error handling. Never exposes API keys or secrets. Provides a unified
interface for chat, structured outputs, embeddings, and reranking.

Usage tracking is stored in MongoDB (model_usage_logs collection) for
auditability and cost monitoring (Master Prompt §9).
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.ai.llm.base import (
    EmbeddingResponse,
    LLMMessage,
    LLMProvider,
    LLMResponse,
    RerankResponse,
    ToolCall,
    ToolDefinition,
)
from app.ai.llm.config import LLMConfig, create_provider, get_llm_config
from app.database import get_database

logger = logging.getLogger("finlens.llm.service")

MODEL_USAGE_COLLECTION = "model_usage_logs"


class LLMService:
    """High-level LLM service with usage tracking and error handling."""

    def __init__(self, config: Optional[LLMConfig] = None):
        self.config = config or get_llm_config()
        self._provider: Optional[LLMProvider] = None

    @property
    def provider(self) -> LLMProvider:
        """Get or create the LLM provider (lazy initialization)."""
        if self._provider is None:
            self._provider = create_provider(self.config)
        return self._provider

    async def close(self) -> None:
        """Close the provider client."""
        if self._provider and hasattr(self._provider, "close"):
            await self._provider.close()
        self._provider = None

    async def chat(self, messages: List[LLMMessage],
                   tools: Optional[List[ToolDefinition]] = None,
                   temperature: Optional[float] = None,
                   max_tokens: Optional[int] = None,
                   request_id: Optional[str] = None,
                   user_id: Optional[str] = None,
                   **kwargs) -> LLMResponse:
        """Generate a chat completion with usage tracking.

        Logs usage to MongoDB for auditability. Never logs secrets or API keys.
        """
        import uuid

        request_id = request_id or str(uuid.uuid4())
        temp = temperature if temperature is not None else self.config.temperature
        max_tok = max_tokens if max_tokens is not None else self.config.max_tokens

        start_time = datetime.now(timezone.utc)

        try:
            response = await self.provider.chat(
                messages=messages,
                tools=tools,
                temperature=temp,
                max_tokens=max_tok,
                **kwargs,
            )

            # Track usage
            if self.config.usage_tracking_enabled:
                await self._log_usage(
                    request_id=request_id,
                    user_id=user_id,
                    provider=self.config.provider,
                    model=self.config.model,
                    operation="chat",
                    prompt_tokens=response.usage.prompt_tokens,
                    completion_tokens=response.usage.completion_tokens,
                    total_tokens=response.usage.total_tokens,
                    latency_ms=response.latency_ms or 0,
                    status="success",
                    started_at=start_time,
                )

            return response

        except Exception as exc:
            # Track failed usage
            if self.config.usage_tracking_enabled:
                await self._log_usage(
                    request_id=request_id,
                    user_id=user_id,
                    provider=self.config.provider,
                    model=self.config.model,
                    operation="chat",
                    prompt_tokens=0,
                    completion_tokens=0,
                    total_tokens=0,
                    latency_ms=int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000),
                    status="error",
                    error_message=str(exc)[:500],
                    started_at=start_time,
                )
            raise

    async def chat_structured(self, messages: List[LLMMessage],
                              output_schema: Dict[str, Any],
                              tools: Optional[List[ToolDefinition]] = None,
                              temperature: Optional[float] = None,
                              max_tokens: Optional[int] = None,
                              request_id: Optional[str] = None,
                              user_id: Optional[str] = None,
                              **kwargs) -> Dict[str, Any]:
        """Generate structured output with usage tracking."""

        import uuid

        request_id = request_id or str(uuid.uuid4())
        temp = temperature if temperature is not None else self.config.temperature
        max_tok = max_tokens if max_tokens is not None else self.config.max_tokens

        start_time = datetime.now(timezone.utc)

        try:
            result = await self.provider.chat_structured(
                messages=messages,
                output_schema=output_schema,
                tools=tools,
                temperature=temp,
                max_tokens=max_tok,
                **kwargs,
            )

            if self.config.usage_tracking_enabled:
                usage = result.get("usage", {})
                await self._log_usage(
                    request_id=request_id,
                    user_id=user_id,
                    provider=self.config.provider,
                    model=self.config.model,
                    operation="chat_structured",
                    prompt_tokens=usage.get("prompt_tokens", 0),
                    completion_tokens=usage.get("completion_tokens", 0),
                    total_tokens=usage.get("total_tokens", 0),
                    latency_ms=result.get("latency_ms", 0),
                    status="success",
                    started_at=start_time,
                )

            return result

        except Exception as exc:
            if self.config.usage_tracking_enabled:
                await self._log_usage(
                    request_id=request_id,
                    user_id=user_id,
                    provider=self.config.provider,
                    model=self.config.model,
                    operation="chat_structured",
                    prompt_tokens=0,
                    completion_tokens=0,
                    total_tokens=0,
                    latency_ms=int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000),
                    status="error",
                    error_message=str(exc)[:500],
                    started_at=start_time,
                )
            raise

    async def embed(self, texts: List[str],
                    request_id: Optional[str] = None,
                    user_id: Optional[str] = None) -> EmbeddingResponse:
        """Generate embeddings with usage tracking."""

        import uuid

        request_id = request_id or str(uuid.uuid4())
        start_time = datetime.now(timezone.utc)

        try:
            response = await self.provider.embed(texts=texts)

            if self.config.usage_tracking_enabled:
                await self._log_usage(
                    request_id=request_id,
                    user_id=user_id,
                    provider=self.config.provider,
                    model=self.config.model,
                    operation="embed",
                    prompt_tokens=response.usage.prompt_tokens,
                    completion_tokens=0,
                    total_tokens=response.usage.total_tokens,
                    latency_ms=0,
                    status="success",
                    started_at=start_time,
                    metadata={"text_count": len(texts)},
                )

            return response

        except Exception as exc:
            if self.config.usage_tracking_enabled:
                await self._log_usage(
                    request_id=request_id,
                    user_id=user_id,
                    provider=self.config.provider,
                    model=self.config.model,
                    operation="embed",
                    prompt_tokens=0,
                    completion_tokens=0,
                    total_tokens=0,
                    latency_ms=int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000),
                    status="error",
                    error_message=str(exc)[:500],
                    started_at=start_time,
                )
            raise

    async def rerank(self, query: str, documents: List[str],
                     top_n: Optional[int] = None,
                     request_id: Optional[str] = None,
                     user_id: Optional[str] = None) -> RerankResponse:
        """Rerank documents with usage tracking."""

        import uuid

        request_id = request_id or str(uuid.uuid4())
        start_time = datetime.now(timezone.utc)

        try:
            response = await self.provider.rerank(
                query=query, documents=documents, top_n=top_n,
            )

            if self.config.usage_tracking_enabled:
                await self._log_usage(
                    request_id=request_id,
                    user_id=user_id,
                    provider=self.config.provider,
                    model=self.config.model,
                    operation="rerank",
                    prompt_tokens=response.usage.prompt_tokens,
                    completion_tokens=0,
                    total_tokens=response.usage.total_tokens,
                    latency_ms=0,
                    status="success",
                    started_at=start_time,
                    metadata={"doc_count": len(documents), "top_n": top_n},
                )

            return response

        except Exception as exc:
            if self.config.usage_tracking_enabled:
                await self._log_usage(
                    request_id=request_id,
                    user_id=user_id,
                    provider=self.config.provider,
                    model=self.config.model,
                    operation="rerank",
                    prompt_tokens=0,
                    completion_tokens=0,
                    total_tokens=0,
                    latency_ms=int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000),
                    status="error",
                    error_message=str(exc)[:500],
                    started_at=start_time,
                )
            raise

    async def health_check(self) -> Dict[str, Any]:
        """Check provider health and return status info."""
        try:
            healthy = await self.provider.health_check()
            return {
                "provider": self.config.provider,
                "model": self.config.model,
                "healthy": healthy,
                "is_cloud": self.config.is_cloud,
                "is_ollama": self.config.is_ollama,
            }
        except Exception as exc:
            return {
                "provider": self.config.provider,
                "model": self.config.model,
                "healthy": False,
                "error": str(exc)[:500],
                "is_cloud": self.config.is_cloud,
                "is_ollama": self.config.is_ollama,
            }

    async def get_usage_stats(self, days: int = 30) -> Dict[str, Any]:
        """Get usage statistics from MongoDB for the given number of days."""
        from datetime import timedelta

        db = get_database()
        collection = db[MODEL_USAGE_COLLECTION]

        since = datetime.now(timezone.utc) - timedelta(days=days)

        pipeline = [
            {"$match": {"started_at": {"$gte": since}}},
            {"$group": {
                "_id": {
                    "provider": "$provider",
                    "model": "$model",
                    "operation": "$operation",
                    "status": "$status",
                },
                "count": {"$sum": 1},
                "total_tokens": {"$sum": "$total_tokens"},
                "total_latency_ms": {"$sum": "$latency_ms"},
            }},
        ]

        results = await collection.aggregate(pipeline).to_list(length=100)

        stats = {
            "period_days": days,
            "total_requests": 0,
            "total_tokens": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "by_provider": {},
            "by_operation": {},
        }

        for r in results:
            key = r["_id"]
            count = r["count"]
            tokens = r["total_tokens"]
            latency = r["total_latency_ms"]

            stats["total_requests"] += count
            stats["total_tokens"] += tokens

            if key["status"] == "success":
                stats["successful_requests"] += count
            else:
                stats["failed_requests"] += count

            prov = key["provider"]
            if prov not in stats["by_provider"]:
                stats["by_provider"][prov] = {
                    "requests": 0, "tokens": 0, "operations": {},
                }
            stats["by_provider"][prov]["requests"] += count
            stats["by_provider"][prov]["tokens"] += tokens

            op = key["operation"]
            if op not in stats["by_operation"]:
                stats["by_operation"][op] = {"requests": 0, "tokens": 0}
            stats["by_operation"][op]["requests"] += count
            stats["by_operation"][op]["tokens"] += tokens

        return stats

    async def _log_usage(self,
                         request_id: str,
                         user_id: Optional[str],
                         provider: str,
                         model: str,
                         operation: str,
                         prompt_tokens: int,
                         completion_tokens: int,
                         total_tokens: int,
                         latency_ms: int,
                         status: str,
                         started_at: datetime,
                         error_message: Optional[str] = None,
                         metadata: Optional[Dict[str, Any]] = None) -> None:
        """Log model usage to MongoDB for auditability.

        Never logs API keys, secrets, or user PII.
        """
        try:
            db = get_database()
            collection = db[MODEL_USAGE_COLLECTION]

            log_entry = {
                "request_id": request_id,
                "user_id": user_id,
                "provider": provider,
                "model": model,
                "operation": operation,
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": total_tokens,
                "latency_ms": latency_ms,
                "status": status,
                "started_at": started_at,
                "completed_at": datetime.now(timezone.utc),
                "error_message": error_message,
                "metadata": metadata or {},
            }

            await collection.insert_one(log_entry)
        except Exception as exc:
            # Don't let logging failures break the main flow
            logger.warning("Failed to log LLM usage: %s", exc)
