"""AI Research Assistant API endpoints.

Provides grounded financial research with tool calling, document retrieval,
financial engine integration, and citation validation. Conversation history
is persisted for chat continuity.
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel

from app.ai.agents.research_assistant import ResearchAssistant
from app.ai.llm.config import get_llm_config
from app.ai.llm.service import LLMService
from app.ai.rag.service import RAGService
from app.ai.rag.chroma import ChromaDBClient

router = APIRouter()

# Singleton research assistant
_research_assistant: Optional[ResearchAssistant] = None


def _get_research_assistant() -> ResearchAssistant:
    """Get or create the research assistant singleton."""
    global _research_assistant
    if _research_assistant is None:
        llm_service = LLMService()
        rag_service = RAGService(chroma_client=ChromaDBClient())
        _research_assistant = ResearchAssistant(
            llm_service=llm_service,
            rag_service=rag_service,
        )
    return _research_assistant


class ResearchRequest(BaseModel):
    """Request body for the research assistant."""

    query: str
    session_id: Optional[str] = None
    company_id: Optional[str] = None
    ticker: Optional[str] = None


class ResearchResponse(BaseModel):
    """Response body for the research assistant."""

    session_id: str
    company: Optional[Dict[str, Any]]
    response: str
    citations: List[Dict[str, Any]]
    facts: List[str]
    calculations: List[str]
    interpretations: List[str]
    financial_data: Dict[str, Any]
    documents_retrieved: int


class ConversationHistoryResponse(BaseModel):
    """Response body for conversation history."""

    session_id: str
    messages: List[Dict[str, Any]]


@router.post(
    "/research",
    response_model=Dict[str, Any],
    tags=["research_assistant"],
)
async def research(
    request: ResearchRequest,
) -> Dict[str, Any]:
    """Run the AI research assistant for a financial research query.

    The assistant:
    1. Identifies the company from the query or parameters
    2. Retrieves verified financial data from the financial engine
    3. Retrieves relevant documents via hybrid RAG
    4. Generates a grounded response with citations
    5. Validates all citations against actual documents
    6. Distinguishes facts, calculations, and interpretations

    Example queries:
    - "Why has Reliance's profitability declined?"
    - "Compare TCS and Infosys."
    - "What happened to HDFC Bank's NIM?"
    - "Is the company generating cash?"
    - "What are the major financial risks?"
    """
    try:
        assistant = _get_research_assistant()
        result = await assistant.research(
            query=request.query,
            session_id=request.session_id,
            user_id=None,  # Auth not implemented yet (Phase 11)
            company_id=request.company_id,
            ticker=request.ticker,
        )
        return result

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Research assistant failed: {exc}",
        )


@router.get(
    "/research/conversations/{session_id}",
    response_model=Dict[str, Any],
    tags=["research_assistant"],
)
async def get_conversation(
    session_id: str,
    limit: int = Query(50, ge=1, le=200, description="Max messages to return"),
) -> Dict[str, Any]:
    """Get conversation history for a research session."""
    try:
        assistant = _get_research_assistant()
        messages = await assistant.get_conversation_history(
            session_id=session_id, limit=limit
        )
        return {
            "session_id": session_id,
            "messages": messages,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve conversation: {exc}",
        )


@router.get(
    "/research/tools",
    response_model=Dict[str, Any],
    tags=["research_assistant"],
)
async def get_available_tools() -> Dict[str, Any]:
    """Get the list of tools available to the research assistant."""
    try:
        assistant = _get_research_assistant()
        tools = []
        for t in assistant.tools:
            tools.append(
                {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.parameters,
                }
            )
        return {
            "tools": tools,
            "count": len(tools),
        }

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve tools: {exc}",
        )


@router.get(
    "/research/config",
    response_model=Dict[str, Any],
    tags=["research_assistant"],
)
async def get_research_config() -> Dict[str, Any]:
    """Get the research assistant configuration (no secrets)."""
    try:
        config = get_llm_config()
        return {
            "llm_provider": config.provider,
            "llm_model": config.model,
            "is_cloud": config.is_cloud,
            "is_ollama": config.is_ollama,
            "temperature": config.temperature,
            "max_retries": config.max_retries,
            "timeout": config.timeout,
            "usage_tracking": config.usage_tracking_enabled,
            "cloud_api_key_configured": bool(config.cloud_api_key),
        }

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve config: {exc}",
        )
