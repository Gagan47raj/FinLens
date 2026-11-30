"""RAG service - orchestrates retrieval, reranking, and citation generation.

Provides source-grounded retrieval for financial document queries.
The LLM is never used for retrieval scoring — all ranking is deterministic.
"""

import logging
from typing import Any, Dict, List, Optional

from app.ai.rag.citations import Citation, CitationGenerator
from app.ai.rag.chroma import ChromaDBClient
from app.ai.rag.reranker import Reranker
from app.ai.rag.retriever import HybridRetriever, RetrievalResult
from app.database import get_database

logger = logging.getLogger("finlens.rag.service")


class RAGService:
    """RAG service for source-grounded financial document retrieval."""

    def __init__(
        self,
        chroma_client: Optional[ChromaDBClient] = None,
        embedding_fn: Optional[Any] = None,
        top_k: int = 10,
    ):
        self.chroma_client = chroma_client
        self.embedding_fn = embedding_fn
        self.top_k = top_k
        self.retriever: Optional[HybridRetriever] = None
        self.reranker = Reranker(top_k=top_k)
        self.citation_generator: Optional[CitationGenerator] = None

    def _ensure_components(self) -> None:
        """Initialize retriever and citation generator if not done."""
        if self.retriever is None:
            self.retriever = HybridRetriever(
                chroma_client=self.chroma_client,
                embedding_fn=self.embedding_fn,
            )
        if self.citation_generator is None:
            from app.database import get_database

            self.citation_generator = CitationGenerator(
                db_client=get_database()
            )

    async def retrieve_and_rerank(
        self,
        query: str,
        company_id: Optional[str] = None,
        ticker: Optional[str] = None,
        document_type: Optional[str] = None,
        financial_year: Optional[int] = None,
        quarter: Optional[int] = None,
        top_k: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Retrieve relevant documents and rerank them.

        Returns:
            Dict with 'results' (list of reranked results), 'query', and
            'total_found'.
        """
        self._ensure_components()
        k = top_k or self.top_k

        # Stage 1: Hybrid retrieval
        retrieval_results = await self.retriever.retrieve(
            query=query,
            company_id=company_id,
            ticker=ticker,
            document_type=document_type,
            financial_year=financial_year,
            quarter=quarter,
            top_k=top_k * 3,  # Retrieve more for reranking
        )

        # Stage 2: Reranking
        reranked = self.reranker.rerank(
            query=query, results=retrieval_results, top_k=k
        )

        # Convert to dicts for API response
        result_dicts = []
        for r in reranked:
            result_dicts.append(
                {
                    "content": r.content,
                    "score": r.score,
                    "source": r.source,
                    "document_id": r.document_id,
                    "chunk_id": r.chunk_id,
                    "page_number": r.page_number,
                    "section": r.section,
                    "company_id": r.company_id,
                    "ticker": r.ticker,
                    "metadata": r.metadata,
                }
            )

        return {
            "query": query,
            "results": result_dicts,
            "total_found": len(result_dicts),
        }

    async def generate_citations(
        self,
        retrieval_results: List[Dict[str, Any]],
        query: str,
        max_citations: int = 5,
    ) -> List[Dict[str, Any]]:
        """Generate validated citations from retrieval results.

        Each citation is validated against actual document chunks.
        Invalid citations are excluded.
        """
        self._ensure_components()

        # Convert dict results back to RetrievalResult-like objects for citation gen
        citation_results = []
        for r in retrieval_results:
            citation_results.append(
                type(
                    "CitationResult",
                    (),
                    {
                        "content": r.get("content", ""),
                        "score": r.get("score", 0.0),
                        "source": r.get("source", "unknown"),
                        "document_id": r.get("document_id"),
                        "chunk_id": r.get("chunk_id"),
                        "page_number": r.get("page_number"),
                        "section": r.get("section"),
                        "company_id": r.get("company_id"),
                        "ticker": r.get("ticker"),
                        "metadata": r.get("metadata", {}),
                    },
                )()
            )

        citations = await self.citation_generator.generate_citations(
            retrieval_results=citation_results,
            query=query,
            max_citations=max_citations,
        )

        # Validate each citation against actual chunks
        db = get_database()
        chunks_collection = db["document_chunks"]
        all_chunks: List[Dict[str, Any]] = []
        async for chunk in chunks_collection.find({}):
            all_chunks.append(chunk)

        validated: List[Dict[str, Any]] = []
        for c in citations:
            is_valid = await self.citation_generator.validate_citation(
                c, document_chunks=all_chunks
            )
            if is_valid:
                validated.append(c.to_dict())

        return validated

    async def search_documents(
        self,
        query: str,
        company_id: Optional[str] = None,
        ticker: Optional[str] = None,
        document_type: Optional[str] = None,
        financial_year: Optional[int] = None,
        quarter: Optional[int] = None,
        top_k: int = 10,
        include_citations: bool = True,
    ) -> Dict[str, Any]:
        """Full RAG search: retrieve, rerank, and optionally generate citations.

        This is the main entry point for document search in the AI research
        assistant. All results are source-grounded with validated citations.
        """
        # Retrieve and rerank
        search_result = await self.retrieve_and_rerank(
            query=query,
            company_id=company_id,
            ticker=ticker,
            document_type=document_type,
            financial_year=financial_year,
            quarter=quarter,
            top_k=top_k,
        )

        result: Dict[str, Any] = {
            "query": query,
            "results": search_result["results"],
            "total_found": search_result["total_found"],
            "citations": [],
        }

        # Generate citations if requested
        if include_citations and search_result["results"]:
            citations = await self.generate_citations(
                retrieval_results=search_result["results"],
                query=query,
                max_citations=min(5, top_k),
            )
            result["citations"] = citations

        return result
