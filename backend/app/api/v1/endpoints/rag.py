"""RAG search API endpoints.

Provides source-grounded document retrieval with validated citations.
All retrieval and reranking is deterministic — no LLM involvement in scoring.
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.ai.rag.service import RAGService
from app.ai.rag.chroma import ChromaDBClient

router = APIRouter()

# Singleton RAG service (initialized lazily)
_rag_service: Optional[RAGService] = None


def _get_rag_service() -> RAGService:
    """Get or create the RAG service singleton."""
    global _rag_service
    if _rag_service is None:
        chroma_client = ChromaDBClient()
        _rag_service = RAGService(chroma_client=chroma_client)
    return _rag_service


@router.post(
    "/rag/search",
    response_model=Dict[str, Any],
    tags=["rag"],
)
async def rag_search(
    query: str,
    company_id: Optional[str] = Query(None, description="Filter by company ID"),
    ticker: Optional[str] = Query(None, description="Filter by ticker"),
    document_type: Optional[str] = Query(
        None, description="Filter by document type"
    ),
    financial_year: Optional[int] = Query(
        None, description="Filter by fiscal year"
    ),
    quarter: Optional[int] = Query(None, description="Filter by quarter"),
    top_k: int = Query(10, ge=1, le=50, description="Max results"),
    include_citations: bool = Query(
        True, description="Include validated citations"
    ),
) -> Dict[str, Any]:
    """Search financial documents using hybrid RAG retrieval.

    Performs hybrid retrieval (vector + keyword + metadata filtering),
    deterministic reranking, and optional citation generation. All results
    are source-grounded with validated citations referencing actual document
    chunks and pages.

    Example query: "What are the major financial risks in Reliance's annual report?"
    """
    try:
        service = _get_rag_service()
        result = await service.search_documents(
            query=query,
            company_id=company_id,
            ticker=ticker,
            document_type=document_type,
            financial_year=financial_year,
            quarter=quarter,
            top_k=top_k,
            include_citations=include_citations,
        )
        return result
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RAG search failed: {exc}",
        )


@router.get(
    "/rag/citations/validate",
    response_model=Dict[str, Any],
    tags=["rag"],
)
async def validate_citation(
    document_id: str = Query(..., description="Document ID to validate"),
    page_number: Optional[int] = Query(
        None, description="Page number to validate"
    ),
    section: Optional[str] = Query(None, description="Section to validate"),
) -> Dict[str, Any]:
    """Validate that a citation references an actual document chunk.

    Returns whether the citation is valid and the matching chunk content.
    """
    from app.database import get_database

    db = get_database()
    collection = db["document_chunks"]

    filter_query: Dict[str, Any] = {"document_id": document_id}
    if page_number is not None:
        filter_query["page_number"] = page_number
    if section is not None:
        filter_query["section"] = section

    chunk = await collection.find_one(filter_query)

    if chunk:
        return {
            "valid": True,
            "document_id": document_id,
            "chunk_id": str(chunk.get("_id")),
            "content": chunk.get("content"),
            "page_number": chunk.get("page_number"),
            "section": chunk.get("section"),
        }

    return {
        "valid": False,
        "document_id": document_id,
        "reason": "No matching document chunk found",
    }
