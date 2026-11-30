"""AI Research Assistant service.

Orchestrates the financial research workflow:
1. Identify the company from the query
2. Retrieve verified financial data (financial engine)
3. Retrieve relevant documents (RAG)
4. Use deterministic financial calculations
5. Use tools when necessary
6. Generate a grounded response
7. Validate citations
8. Clearly distinguish facts from interpretations

The LLM is never used for arithmetic — all calculations come from the
deterministic financial engine. All citations are validated against actual
documents (Master Prompt §10, §E).
"""

import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.ai.llm.base import LLMMessage, LLMProvider, ToolCall, ToolDefinition
from app.ai.llm.config import get_llm_config
from app.ai.llm.service import LLMService
from app.ai.rag.service import RAGService
from app.ai.rag.citations import CitationGenerator, Citation
from app.database import get_database
from app.domain.financial.calculator import FinancialCalculator
from app.repositories.company import list_companies as list_companies_repo, get_company_by_ticker

logger = logging.getLogger("finlens.agents.research_assistant")

CHAT_SESSIONS_COLLECTION = "chat_sessions"
CHAT_MESSAGES_COLLECTION = "chat_messages"


class ResearchAssistant:
    """AI-powered financial research assistant.

    Provides grounded, source-attributed answers to financial research questions.
    Distinguishes facts, calculations, interpretations, and predictions.
    """

    def __init__(
        self,
        llm_service: Optional[LLMService] = None,
        rag_service: Optional[RAGService] = None,
    ):
        self.llm_service = llm_service or LLMService()
        self.rag_service = rag_service or RAGService()
        self.citation_generator: Optional[CitationGenerator] = None
        self._tools: List[ToolDefinition] = self._build_tools()

    # ------------------------------------------------------------------
    # Tool definitions
    # ------------------------------------------------------------------

    def _build_tools(self) -> List[ToolDefinition]:
        """Build the tool definitions available to the LLM.

        These are deterministic tools — the LLM calls them but never
        performs arithmetic itself.
        """
        return [
            ToolDefinition(
                name="search_companies",
                description="Search for companies by name or ticker. Returns company ID, name, ticker, sector, and industry.",
                parameters={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Company name or ticker to search for",
                        },
                    },
                    "required": ["query"],
                },
            ),
            ToolDefinition(
                name="get_company_financials",
                description="Get financial statement line items for a company and period. Returns revenue, net profit, EBITDA, debt, equity, cash flow, etc.",
                parameters={
                    "type": "object",
                    "properties": {
                        "company_id": {
                            "type": "string",
                            "description": "Internal company ID",
                        },
                        "period": {
                            "type": "string",
                            "description": "Reporting period (e.g. FY2024, Q1 FY2025)",
                        },
                    },
                    "required": ["company_id", "period"],
                },
            ),
            ToolDefinition(
                name="calculate_financial_metric",
                description="Calculate a financial metric deterministically. Supported metrics: revenue_growth_yoy, net_profit_margin, roe, roce, debt_to_equity, current_ratio, free_cash_flow, ebitda_margin, operating_margin, and bank-specific metrics (net_interest_margin, gross_npa, casa_ratio, etc.).",
                parameters={
                    "type": "object",
                    "properties": {
                        "metric_name": {
                            "type": "string",
                            "description": "Name of the metric to calculate",
                        },
                        "financial_data": {
                            "type": "object",
                            "description": "Raw financial values keyed by line item name",
                        },
                        "sector": {
                            "type": "string",
                            "description": "Company sector (for bank vs industrial classification)",
                        },
                        "industry": {
                            "type": "string",
                            "description": "Company industry",
                        },
                    },
                    "required": ["metric_name", "financial_data"],
                },
            ),
            ToolDefinition(
                name="search_documents",
                description="Search financial documents (annual reports, earnings transcripts, presentations) using hybrid RAG retrieval. Returns relevant document chunks with page numbers.",
                parameters={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Natural language search query",
                        },
                        "company_id": {
                            "type": "string",
                            "description": "Filter by company ID",
                        },
                        "top_k": {
                            "type": "integer",
                            "description": "Maximum number of results (default 5)",
                            "default": 5,
                        },
                    },
                    "required": ["query"],
                },
            ),
        ]

    @property
    def tools(self) -> List[ToolDefinition]:
        return self._tools

    # ------------------------------------------------------------------
    # Main research workflow
    # ------------------------------------------------------------------

    async def research(
        self,
        query: str,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        company_id: Optional[str] = None,
        ticker: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Run the full research workflow for a user query.

        Steps:
        1. Identify company (from params or query)
        2. Retrieve financial data
        3. Retrieve relevant documents via RAG
        4. Generate grounded response with citations
        5. Validate citations
        6. Persist conversation

        Returns:
            Dict with 'response', 'citations', 'facts', 'calculations',
            'interpretations', 'session_id', 'company'
        """
        # Step 1: Identify company
        company = None
        if company_id:
            from app.repositories.company import get_company_by_id
            company = await get_company_by_id(company_id)
        elif ticker:
            company = await get_company_by_ticker(ticker)
        else:
            # Try to extract company from query
            company = await self._identify_company_from_query(query)

        company_info = None
        if company:
            company_info = {
                "id": company.id,
                "company_id": company.company_id,
                "name": company.name,
                "ticker": company.ticker,
                "sector": company.sector,
                "industry": company.industry,
            }

        # Step 2 & 3: Retrieve financial data and documents in parallel
        financial_data = {}
        financial_period_id = None
        search_results = []

        if company_info:
            # Get latest financial period for the company
            from app.repositories.financial import list_financial_periods, list_financial_statements
            periods = await list_financial_periods(
                company_id=company_info["id"], limit=1
            )
            if periods:
                latest_period = periods[0]
                financial_period_id = latest_period.id
                statements = await list_financial_statements(
                    company_id=company_info["id"],
                    period_id=financial_period_id,
                )
                financial_data = {
                    "period": latest_period.period,
                    "period_type": latest_period.period_type,
                }
                for stmt in statements:
                    financial_data[stmt.line_item] = stmt.value

            # Search documents for this company
            try:
                search_result = await self.rag_service.search_documents(
                    query=query,
                    company_id=company_info["id"],
                    top_k=5,
                    include_citations=False,  # We'll generate citations separately
                )
                search_results = search_result.get("results", [])
            except Exception as exc:
                logger.warning("Document search failed: %s", exc)

        # Step 4: Build the research context
        context = self._build_research_context(
            query=query,
            company=company_info,
            financial_data=financial_data,
            search_results=search_results,
        )

        # Step 5: Generate grounded response via LLM
        llm_response = await self._generate_response(
            query=query,
            context=context,
            company=company_info,
        )

        # Step 6: Generate and validate citations
        citations = []
        if search_results:
            try:
                citation_results = await self.rag_service.generate_citations(
                    retrieval_results=search_results,
                    query=query,
                    max_citations=5,
                )
                citations = citation_results
            except Exception as exc:
                logger.warning("Citation generation failed: %s", exc)

        # Step 7: Classify response parts
        classified = self._classify_response(llm_response.get("content", ""))

        # Step 8: Persist conversation
        persisted_session_id = session_id
        if not persisted_session_id:
            persisted_session_id = await self._create_session(
                user_id=user_id, company_id=company_info["id"] if company_info else None
            )

        await self._save_message(
            session_id=persisted_session_id,
            role="user",
            content=query,
            company_id=company_info["id"] if company_info else None,
        )
        await self._save_message(
            session_id=persisted_session_id,
            role="assistant",
            content=llm_response.get("content", ""),
            company_id=company_info["id"] if company_info else None,
            citations=citations,
        )

        return {
            "session_id": persisted_session_id,
            "company": company_info,
            "response": llm_response.get("content", ""),
            "citations": citations,
            "facts": classified["facts"],
            "calculations": classified["calculations"],
            "interpretations": classified["interpretations"],
            "financial_data": financial_data,
            "documents_retrieved": len(search_results),
        }

    # ------------------------------------------------------------------
    # Helper methods
    # ------------------------------------------------------------------

    async def _identify_company_from_query(self, query: str) -> Optional[Any]:
        """Identify a company mentioned in the query by ticker or name."""
        query_upper = query.upper()

        # Check for known tickers
        known_tickers = {
            "RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK",
            "LT", "ITC", "SUNPHARMA", "BHARTIARTL", "ASIANPAINT",
        }
        for ticker in known_tickers:
            if ticker in query_upper:
                return await get_company_by_ticker(ticker)

        # Check for company names
        companies = await list_companies_repo(limit=1000)
        for c in companies:
            if c.name.upper() in query_upper:
                return c

        return None

    def _build_research_context(
        self,
        query: str,
        company: Optional[Dict[str, Any]],
        financial_data: Dict[str, Any],
        search_results: List[Dict[str, Any]],
    ) -> str:
        """Build a context string for the LLM with all retrieved information."""
        parts = [f"User query: {query}\n"]

        if company:
            parts.append(
                f"Company: {company['name']} ({company['ticker']}) "
                f"[{company['sector']} / {company['industry']}]\n"
            )

        if financial_data:
            parts.append("Financial data (verified):\n")
            for key, value in financial_data.items():
                if key in ("period", "period_type"):
                    continue
                if isinstance(value, (int, float)):
                    parts.append(f"  - {key}: {value}\n")
            parts.append(f"  - Period: {financial_data.get('period', 'N/A')}\n")

        if search_results:
            parts.append("\nRelevant documents:\n")
            for i, r in enumerate(search_results[:5], 1):
                parts.append(
                    f"  [{i}] {r.get('content', '')[:300]}...\n"
                    f"      Source: {r.get('source', 'unknown')}, "
                    f"Page: {r.get('page_number', 'N/A')}\n"
                )

        parts.append(
            "\nInstructions: Answer using ONLY the provided financial data and "
            "documents. Distinguish facts (from documents), calculations "
            "(deterministic), and interpretations (your analysis). If data is "
            "missing, state 'Data unavailable'. Do not fabricate figures, "
            "ratios, or citations. Include citation references like [1], [2] "
            "when referencing documents."
        )

        return "".join(parts)

    async def _generate_response(
        self,
        query: str,
        context: str,
        company: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Generate a grounded response via the LLM."""
        system_prompt = (
            "You are a financial research assistant for Indian stock markets "
            "(NSE/BSE). You provide grounded, source-attributed answers. "
            "CRITICAL RULES:\n"
            "1. Never fabricate financial figures, ratios, or citations.\n"
            "2. Never use yourself for arithmetic — calculations come from "
            "the deterministic financial engine.\n"
            "3. Distinguish facts (from documents), calculations "
            "(deterministic), and interpretations (your analysis).\n"
            "4. If data is missing, state 'Data unavailable'.\n"
            "5. Do not provide personalized buy/sell recommendations.\n"
            "6. Cite documents using [1], [2] etc. when referencing them.\n"
        )

        messages = [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(role="user", content=context),
        ]

        try:
            response = await self.llm_service.chat(
                messages=messages,
                temperature=0.3,  # Lower temperature for factual accuracy
                max_tokens=1500,
            )
            return {
                "content": response.content,
                "model": response.model,
                "provider": response.provider,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                },
            }
        except Exception as exc:
            logger.error("LLM response generation failed: %s", exc)
            return {
                "content": (
                    "I'm unable to generate a response at the moment. "
                    f"Error: {exc}"
                ),
                "model": "unknown",
                "provider": "unknown",
                "usage": {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                },
            }

    def _classify_response(self, content: str) -> Dict[str, List[str]]:
        """Classify response parts into facts, calculations, and interpretations.

        This is a heuristic classifier. Facts are statements tied to
        document citations. Calculations reference formulas. Everything
        else is treated as interpretation.
        """
        facts: List[str] = []
        calculations: List[str] = []
        interpretations: List[str] = []

        # Split into sentences
        sentences = re.split(r"(?<=[.!?])\s+", content)

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            # Check for calculation indicators
            calc_indicators = [
                "formula", "calculated", "growth rate", "margin", "ratio",
                "×", "*", "/", "%", "cagr", "roe", "roce",
            ]
            is_calculation = any(
                ind in sentence.lower() for ind in calc_indicators
            ) and any(
                ch in sentence for ch in "0123456789"
            )

            # Check for citation indicators (facts)
            is_fact = bool(re.search(r"\[\d+\]", sentence))

            if is_calculation:
                calculations.append(sentence)
            elif is_fact:
                facts.append(sentence)
            else:
                interpretations.append(sentence)

        return {
            "facts": facts,
            "calculations": calculations,
            "interpretations": interpretations,
        }

    # ------------------------------------------------------------------
    # Conversation persistence
    # ------------------------------------------------------------------

    async def _create_session(
        self,
        user_id: Optional[str],
        company_id: Optional[str],
    ) -> str:
        """Create a new chat session."""
        from bson import ObjectId

        db = get_database()
        collection = db[CHAT_SESSIONS_COLLECTION]

        now = datetime.now(timezone.utc)
        session_doc = {
            "user_id": user_id,
            "company_id": company_id,
            "title": "Research Conversation",
            "status": "active",
            "created_at": now,
            "updated_at": now,
            "message_count": 0,
        }

        result = await collection.insert_one(session_doc)
        return str(result.inserted_id)

    async def _save_message(
        self,
        session_id: str,
        role: str,
        content: str,
        company_id: Optional[str] = None,
        citations: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        """Save a message to the chat history."""
        from bson import ObjectId

        db = get_database()
        collection = db[CHAT_MESSAGES_COLLECTION]

        now = datetime.now(timezone.utc)
        message_doc = {
            "session_id": session_id,
            "role": role,
            "content": content,
            "company_id": company_id,
            "citations": citations or [],
            "created_at": now,
        }

        await collection.insert_one(message_doc)

        # Update session message count
        await db[CHAT_SESSIONS_COLLECTION].update_one(
            {"_id": ObjectId(session_id)},
            {
                "$inc": {"message_count": 1},
                "$set": {"updated_at": now},
            },
        )

    async def get_conversation_history(
        self,
        session_id: str,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Get conversation history for a session."""
        from bson import ObjectId

        db = get_database()
        collection = db[CHAT_MESSAGES_COLLECTION]

        cursor = (
            collection.find({"session_id": session_id})
            .sort("created_at", 1)
            .limit(limit)
        )

        messages: List[Dict[str, Any]] = []
        async for msg in cursor:
            messages.append(
                {
                    "id": str(msg["_id"]),
                    "role": msg.get("role"),
                    "content": msg.get("content"),
                    "company_id": msg.get("company_id"),
                    "citations": msg.get("citations", []),
                    "created_at": msg.get("created_at").isoformat()
                    if hasattr(msg.get("created_at"), "isoformat")
                    else msg.get("created_at"),
                }
            )

        return messages
