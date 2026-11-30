"""Hybrid retrieval: vector + BM25/keyword + metadata filtering."""

import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger("finlens.rag.retriever")


@dataclass
class RetrievalResult:
    """A single retrieval result with source attribution."""

    content: str
    score: float
    source: str
    document_id: Optional[str] = None
    chunk_id: Optional[str] = None
    page_number: Optional[int] = None
    section: Optional[str] = None
    company_id: Optional[str] = None
    ticker: Optional[str] = None
    document_type: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    retrieval_type: str = "hybrid"  # "vector", "keyword", "hybrid"


class HybridRetriever:
    """Hybrid retrieval combining vector search, keyword search, and metadata filtering.

    Stages:
    1. Vector retrieval (semantic similarity via ChromaDB embeddings)
    2. BM25/keyword retrieval (lexical matching)
    3. Metadata filtering (company, ticker, document type, period, etc.)
    4. Result fusion and deduplication
    """

    def __init__(
        self,
        chroma_client: Optional[Any] = None,
        embedding_fn: Optional[Any] = None,
    ):
        self.chroma_client = chroma_client
        self.embedding_fn = embedding_fn

    async def retrieve(
        self,
        query: str,
        company_id: Optional[str] = None,
        ticker: Optional[str] = None,
        document_type: Optional[str] = None,
        financial_year: Optional[int] = None,
        quarter: Optional[int] = None,
        top_k: int = 10,
        vector_weight: float = 0.6,
        keyword_weight: float = 0.4,
    ) -> List[RetrievalResult]:
        """Retrieve relevant document chunks using hybrid search.

        Args:
            query: Natural language query.
            company_id: Filter by company.
            ticker: Filter by ticker.
            document_type: Filter by document type.
            financial_year: Filter by fiscal year.
            quarter: Filter by quarter.
            top_k: Maximum number of results to return.
            vector_weight: Weight for vector scores (0-1).
            keyword_weight: Weight for keyword scores (0-1).

        Returns:
            List of RetrievalResult sorted by combined score.
        """
        # Build metadata filter
        where: Dict[str, Any] = {}
        if company_id:
            where["company_id"] = company_id
        if ticker:
            where["ticker"] = ticker.upper()
        if document_type:
            where["document_type"] = document_type
        if financial_year is not None:
            where["financial_year"] = financial_year
        if quarter is not None:
            where["quarter"] = quarter

        vector_results: List[RetrievalResult] = []
        keyword_results: List[RetrievalResult] = []

        # Stage 1: Vector retrieval
        if self.chroma_client and self.chroma_client.available and self.embedding_fn:
            try:
                query_embedding = self.embedding_fn(query)
                chroma_results = await self.chroma_client.query(
                    query_embedding=query_embedding,
                    n_results=top_k * 3,
                    where=where if where else None,
                )
                if chroma_results:
                    ids = chroma_results.get("ids", [[]])[0]
                    documents = chroma_results.get("documents", [[]])[0]
                    metadatas = chroma_results.get("metadatas", [[]])[0]
                    distances = chroma_results.get("distances", [[]])[0]

                    for i, doc_id in enumerate(ids):
                        distance = distances[i] if i < len(distances) else 1.0
                        # Convert distance to similarity score (0-1, higher is better)
                        score = max(0.0, 1.0 - distance)
                        vector_results.append(
                            RetrievalResult(
                                content=documents[i] if i < len(documents) else "",
                                score=score,
                                source=metadatas[i].get("source", "unknown")
                                if i < len(metadatas)
                                else "unknown",
                                document_id=metadatas[i].get("document_id")
                                if i < len(metadatas)
                                else None,
                                chunk_id=doc_id,
                                page_number=metadatas[i].get("page_number")
                                if i < len(metadatas)
                                else None,
                                section=metadatas[i].get("section")
                                if i < len(metadatas)
                                else None,
                                company_id=metadatas[i].get("company_id")
                                if i < len(metadatas)
                                else company_id,
                                ticker=metadatas[i].get("ticker")
                                if i < len(metadatas)
                                else ticker,
                                document_type=metadatas[i].get("document_type")
                                if i < len(metadatas)
                                else document_type,
                                metadata=metadatas[i] if i < len(metadatas) else {},
                                retrieval_type="vector",
                            )
                        )
            except Exception as exc:
                logger.error("Vector retrieval failed: %s", exc)

        # Stage 2: Keyword/BM25 retrieval from MongoDB document_chunks
        keyword_results = await self._keyword_retrieval(
            query=query,
            where=where if where else None,
            top_k=top_k * 3,
        )

        # Stage 3: Fuse results
        fused = self._fuse_results(
            vector_results, keyword_results, vector_weight, keyword_weight
        )

        # Stage 4: Return top_k
        return fused[:top_k]

    async def _keyword_retrieval(
        self,
        query: str,
        where: Optional[Dict[str, Any]],
        top_k: int,
    ) -> List[RetrievalResult]:
        """Keyword retrieval from MongoDB document_chunks using text matching."""
        from app.database import get_database

        results: List[RetrievalResult] = []

        try:
            db = get_database()
            collection = db["document_chunks"]

            # Build MongoDB text search query
            query_terms = [t.strip() for t in query.split() if t.strip()]
            if not query_terms:
                return results

            # Build $or conditions for each query term
            or_conditions = []
            for term in query_terms:
                or_conditions.append(
                    {"content": {"$regex": term, "$options": "i"}}
                )

            mongo_filter: Dict[str, Any] = {}
            if where:
                mongo_filter.update(where)
            if or_conditions:
                mongo_filter["$or"] = or_conditions

            cursor = collection.find(mongo_filter).limit(top_k)
            async for chunk in cursor:
                # Simple TF-IDF-like score based on term frequency
                content = chunk.get("content", "")
                score = 0.0
                content_lower = content.lower()
                for term in query_terms:
                    term_count = content_lower.count(term.lower())
                    score += term_count * 0.1

                if score > 0:
                    results.append(
                        RetrievalResult(
                            content=content,
                            score=min(score, 1.0),
                            source=chunk.get("metadata", {}).get(
                                "source", "unknown"
                            ),
                            document_id=chunk.get("document_id"),
                            chunk_id=str(chunk.get("_id")),
                            page_number=chunk.get("page_number"),
                            section=chunk.get("section"),
                            company_id=chunk.get("company_id"),
                            ticker=chunk.get("ticker"),
                            document_type=chunk.get("metadata", {}).get(
                                "document_type"
                            ),
                            metadata=chunk.get("metadata", {}),
                            retrieval_type="keyword",
                        )
                    )
        except Exception as exc:
            logger.error("Keyword retrieval failed: %s", exc)

        return results

    @staticmethod
    def _fuse_results(
        vector_results: List[RetrievalResult],
        keyword_results: List[RetrievalResult],
        vector_weight: float,
        keyword_weight: float,
    ) -> List[RetrievalResult]:
        """Fuse vector and keyword results by chunk_id, combining scores."""
        fused: Dict[str, RetrievalResult] = {}

        # Add vector results
        for r in vector_results:
            key = r.chunk_id or r.content[:100]
            if key not in fused:
                fused[key] = r
                fused[key].score = r.score * vector_weight
            else:
                fused[key].score += r.score * vector_weight

        # Add keyword results
        for r in keyword_results:
            key = r.chunk_id or r.content[:100]
            if key not in fused:
                r.score = r.score * keyword_weight
                fused[key] = r
            else:
                fused[key].score += r.score * keyword_weight
                fused[key].retrieval_type = "hybrid"

        # Sort by combined score descending
        sorted_results = sorted(fused.values(), key=lambda x: x.score, reverse=True)
        return sorted_results
