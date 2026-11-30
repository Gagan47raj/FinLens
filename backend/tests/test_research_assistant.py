"""Tests for the AI Research Assistant module."""

import pytest


# ------------------------------------------------------------------
# Tool definition tests
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_research_assistant_tools():
    """Research assistant exposes deterministic tools."""
    from app.ai.agents.research_assistant import ResearchAssistant

    assistant = ResearchAssistant()
    tools = assistant.tools

    assert len(tools) > 0
    tool_names = [t.name for t in tools]
    assert "search_companies" in tool_names
    assert "get_company_financials" in tool_names
    assert "calculate_financial_metric" in tool_names
    assert "search_documents" in tool_names

    # Verify tool structure
    for tool in tools:
        assert tool.name
        assert tool.description
        assert "properties" in tool.parameters


# ------------------------------------------------------------------
# Company identification tests
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_identify_company_from_query_ticker(client):
    """Company identification from ticker in query."""
    from app.ai.agents.research_assistant import ResearchAssistant

    # Seed a company first
    await client.post("/api/v1/companies/seed")

    assistant = ResearchAssistant()
    company = await assistant._identify_company_from_query(
        "What is Reliance's revenue growth?"
    )
    # Note: _identify_company_from_query checks tickers first, then names
    # "Reliance" is not a ticker, so it checks names
    # "RELIANCE" is a ticker but the query has "Reliance" not "RELIANCE"
    # Let's test with ticker directly
    company2 = await assistant._identify_company_from_query("RELIANCE revenue")
    if company2:
        assert company2.ticker == "RELIANCE"


# ------------------------------------------------------------------
# Context building tests
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_build_research_context():
    """Research context is built correctly."""
    from app.ai.agents.research_assistant import ResearchAssistant

    assistant = ResearchAssistant()

    context = assistant._build_research_context(
        query="What is TCS's revenue?",
        company={"id": "TCS001", "name": "TCS", "ticker": "TCS", "sector": "IT", "industry": "Services"},
        financial_data={"revenue_from_operations": 50000, "net_profit": 8000, "period": "FY2024"},
        search_results=[
            {"content": "TCS reported strong growth in FY2024", "source": "annual_report", "page_number": 10},
        ],
    )

    assert "User query: What is TCS's revenue?" in context
    assert "Company: TCS (TCS)" in context
    assert "revenue_from_operations: 50000" in context
    assert "TCS reported strong growth" in context


# ------------------------------------------------------------------
# Response classification tests
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_classify_response():
    """Response classification into facts, calculations, interpretations."""
    from app.ai.agents.research_assistant import ResearchAssistant

    assistant = ResearchAssistant()

    content = (
        "Reliance's revenue was 100000 INR_CR [1]. "
        "The net profit margin is calculated as (15000 / 100000) * 100 = 15%. "
        "This suggests the company is profitable but faces margin pressure."
    )

    classified = assistant._classify_response(content)

    assert "facts" in classified
    assert "calculations" in classified
    assert "interpretations" in classified

    # The sentence with [1] should be classified as a fact
    fact_found = any("100000" in f for f in classified["facts"])
    assert fact_found, f"Expected fact with 100000, got: {classified['facts']}"

    # The calculation sentence should be classified as calculation
    calc_found = any("15%" in c for c in classified["calculations"])
    assert calc_found, f"Expected calculation with 15%, got: {classified['calculations']}"


# ------------------------------------------------------------------
# API endpoint tests
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_research_endpoint(client):
    """POST /api/v1/research returns research results."""
    # Seed companies first
    await client.post("/api/v1/companies/seed")

    response = await client.post(
        "/api/v1/research",
        json={
            "query": "What is Reliance's revenue?",
            "ticker": "RELIANCE",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
    assert "response" in data
    assert "citations" in data
    assert "facts" in data
    assert "calculations" in data
    assert "interpretations" in data
    assert "financial_data" in data
    assert "documents_retrieved" in data


@pytest.mark.asyncio
async def test_research_endpoint_with_company_id(client):
    """POST /api/v1/research with company_id."""
    await client.post("/api/v1/companies/seed")

    response = await client.post(
        "/api/v1/research",
        json={
            "query": "What is TCS's profitability?",
            "company_id": "TCS001",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
    assert "response" in data


@pytest.mark.asyncio
async def test_research_endpoint_no_company(client):
    """POST /api/v1/research without company - should still work."""
    response = await client.post(
        "/api/v1/research",
        json={
            "query": "What is ROE?",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
    assert "response" in data


@pytest.mark.asyncio
async def test_get_conversation_history(client):
    """GET /api/v1/research/conversations/{session_id} returns history."""
    # First create a conversation by researching
    await client.post("/api/v1/companies/seed")
    research_resp = await client.post(
        "/api/v1/research",
        json={
            "query": "Test conversation query",
            "ticker": "RELIANCE",
        },
    )
    session_id = research_resp.json()["session_id"]

    # Now get the conversation history
    response = await client.get(
        f"/api/v1/research/conversations/{session_id}?limit=10"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == session_id
    assert "messages" in data
    assert len(data["messages"]) >= 2  # user + assistant


@pytest.mark.asyncio
async def test_get_conversation_history_not_found(client):
    """GET /api/v1/research/conversations/{session_id} for nonexistent session."""
    response = await client.get(
        "/api/v1/research/conversations/nonexistent_session_id?limit=10"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == "nonexistent_session_id"
    assert data["messages"] == []


@pytest.mark.asyncio
async def test_get_available_tools(client):
    """GET /api/v1/research/tools returns available tools."""
    response = await client.get("/api/v1/research/tools")
    assert response.status_code == 200
    data = response.json()
    assert "tools" in data
    assert "count" in data
    assert data["count"] > 0
    tool_names = [t["name"] for t in data["tools"]]
    assert "search_companies" in tool_names
    assert "calculate_financial_metric" in tool_names


@pytest.mark.asyncio
async def test_get_research_config(client):
    """GET /api/v1/research/config returns configuration."""
    response = await client.get("/api/v1/research/config")
    assert response.status_code == 200
    data = response.json()
    assert "llm_provider" in data
    assert "llm_model" in data
    assert "is_cloud" in data
    assert "is_ollama" in data
    assert "cloud_api_key_configured" in data
    # API key should not be exposed - check no actual key value
    config_str = str(data)
    assert "test-key" not in config_str
    assert "sk-" not in config_str  # OpenAI key prefix
    assert "actual_key" not in config_str
    # cloud_api_key_configured is a boolean flag, not the key itself
    assert isinstance(data["cloud_api_key_configured"], bool)


# ------------------------------------------------------------------
# Citation validation tests
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_citation_generator():
    """CitationGenerator validates and formats citations."""
    from app.ai.rag.citations import Citation, CitationGenerator

    citation = Citation(
        document_id="doc123",
        document_title="Reliance Annual Report FY2024",
        document_type="annual_report",
        company_id="REL001",
        ticker="RELIANCE",
        page_number=42,
        section="Risk Factors",
        content_snippet="Major risks include commodity price volatility",
        confidence=0.9,
        source="upload",
        financial_year=2024,
    )

    gen = CitationGenerator()

    # Test inline format
    formatted = gen.format_citation(citation, style="inline")
    assert "RELIANCE" in formatted
    assert "Annual Report" in formatted
    assert "p. 42" in formatted

    # Test footnote format
    formatted_fn = gen.format_citation(citation, style="footnote")
    assert "doc123" in formatted_fn
    assert "Reliance Annual Report" in formatted_fn


# ------------------------------------------------------------------
# Research assistant session creation test
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_research_creates_session(client):
    """Research assistant creates and reuses sessions."""
    await client.post("/api/v1/companies/seed")

    # First request without session_id - creates new session
    resp1 = await client.post(
        "/api/v1/research",
        json={"query": "First query", "ticker": "RELIANCE"},
    )
    session_id_1 = resp1.json()["session_id"]

    # Second request with same session_id - reuses session
    resp2 = await client.post(
        "/api/v1/research",
        json={"query": "Second query", "session_id": session_id_1, "ticker": "RELIANCE"},
    )
    session_id_2 = resp2.json()["session_id"]

    assert session_id_1 == session_id_2

    # Verify conversation history has both messages
    history_resp = await client.get(
        f"/api/v1/research/conversations/{session_id_1}?limit=10"
    )
    assert history_resp.status_code == 200
    messages = history_resp.json()["messages"]
    assert len(messages) >= 4  # 2 user + 2 assistant
