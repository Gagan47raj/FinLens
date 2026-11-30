"""LLM API endpoints.

Provides chat, structured output, embedding, reranking, and health check
endpoints. All LLM calls go through the provider abstraction (Ollama or
cloud). API keys are never exposed to the frontend or logged.
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel

from app.ai.llm.base import (
    EmbeddingProvider,
    LLMMessage,
    ToolCall,
    ToolDefinition,
)
from app.ai.llm.config import get_llm_config
from app.ai.llm.service import LLMService


class ChatRequest(BaseModel):
    """Request body for chat endpoint."""

    messages: List[Dict[str, Any]]
    tools: Optional[List[Dict[str, Any]]] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None


class EmbedRequest(BaseModel):
    """Request body for embedding endpoint."""

    texts: List[str]


class RerankRequest(BaseModel):
    """Request body for reranking endpoint."""

    query: str
    documents: List[str]
    top_n: Optional[int] = None

router = APIRouter()

# Singleton LLM service
_llm_service: Optional[LLMService] = None


def _get_service() -> LLMService:
    """Get or create the LLM service singleton."""
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService()
    return _llm_service


@router.post(
    "/llm/chat",
    response_model=Dict[str, Any],
    tags=["llm"],
)
async def llm_chat(
    request: ChatRequest,
) -> Dict[str, Any]:
    """Generate a chat completion.

    Messages are passed through to the configured LLM provider (Ollama or
    cloud). No API keys are exposed.
    """
    try:
        service = _get_service()

        llm_messages = [
            LLMMessage(
                role=m.get("role", "user"),
                content=m.get("content", ""),
                tool_calls=m.get("tool_calls"),
                name=m.get("name"),
            )
            for m in request.messages
        ]

        llm_tools: Optional[List[ToolDefinition]] = None
        if request.tools:
            llm_tools = [
                ToolDefinition(
                    name=t.get("name", ""),
                    description=t.get("description", ""),
                    parameters=t.get("parameters", {}),
                )
                for t in request.tools
            ]

        response = await service.chat(
            messages=llm_messages,
            tools=llm_tools,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
        )

        return response.to_dict()

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"LLM chat failed: {exc}",
        )


@router.post(
    "/llm/chat/structured",
    response_model=Dict[str, Any],
    tags=["llm"],
)
async def llm_chat_structured(
    messages: List[Dict[str, Any]],
    output_schema: Dict[str, Any],
    tools: Optional[List[Dict[str, Any]]] = None,
    temperature: Optional[float] = Query(
        None, description="Sampling temperature (0-2)"
    ),
    max_tokens: Optional[int] = Query(
        None, description="Maximum tokens to generate"
    ),
) -> Dict[str, Any]:
    """Generate a structured output matching the given JSON schema.

    The model is prompted to return JSON matching output_schema. The result
    includes a schema_valid flag indicating whether parsing succeeded.
    """
    try:
        service = _get_service()

        llm_messages = [
            LLMMessage(
                role=m.get("role", "user"),
                content=m.get("content", ""),
            )
            for m in messages
        ]

        llm_tools: Optional[List[ToolDefinition]] = None
        if tools:
            llm_tools = [
                ToolDefinition(
                    name=t.get("name", ""),
                    description=t.get("description", ""),
                    parameters=t.get("parameters", {}),
                )
                for t in tools
            ]

        result = await service.chat_structured(
            messages=llm_messages,
            output_schema=output_schema,
            tools=llm_tools,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return result

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"LLM structured output failed: {exc}",
        )


@router.post(
    "/llm/embed",
    response_model=Dict[str, Any],
    tags=["llm"],
)
async def llm_embed(
    request: EmbedRequest,
) -> Dict[str, Any]:
    """Generate embeddings for a list of texts."""
    try:
        service = _get_service()
        response = await service.embed(texts=request.texts)

        return {
            "embeddings": response.embeddings,
            "model": response.model,
            "provider": response.provider,
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            },
        }

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"LLM embedding failed: {exc}",
        )


@router.post(
    "/llm/rerank",
    response_model=Dict[str, Any],
    tags=["llm"],
)
async def llm_rerank(
    request: RerankRequest,
) -> Dict[str, Any]:
    """Rerank documents by relevance to the query."""
    try:
        service = _get_service()
        response = await service.rerank(
            query=request.query,
            documents=request.documents,
            top_n=request.top_n,
        )

        return {
            "results": response.results,
            "model": response.model,
            "provider": response.provider,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"LLM rerank failed: {exc}",
        )


@router.get(
    "/llm/health",
    response_model=Dict[str, Any],
    tags=["llm"],
)
async def llm_health() -> Dict[str, Any]:
    """Check LLM provider health and configuration status."""
    try:
        service = _get_service()
        health = await service.health_check()

        # Add configuration info (no secrets)
        config = get_llm_config()
        health["config"] = {
            "provider": config.provider,
            "model": config.model,
            "is_cloud": config.is_cloud,
            "is_ollama": config.is_ollama,
            "timeout": config.timeout,
            "max_retries": config.max_retries,
            "temperature": config.temperature,
            "usage_tracking": config.usage_tracking_enabled,
            # Never expose API keys
            "cloud_api_key_configured": bool(config.cloud_api_key),
        }

        return health

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"LLM health check failed: {exc}",
        )


@router.get(
    "/llm/usage",
    response_model=Dict[str, Any],
    tags=["llm"],
)
async def llm_usage(
    days: int = Query(30, ge=1, le=365, description="Number of days to look back")
) -> Dict[str, Any]:
    """Get LLM usage statistics for auditability."""
    try:
        service = _get_service()
        stats = await service.get_usage_stats(days=days)
        return stats

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"LLM usage stats failed: {exc}",
        )
