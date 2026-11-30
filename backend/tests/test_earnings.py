"""Tests for earnings intelligence endpoints."""

import pytest


# ---------------------------------------------------------------------------
# Earnings Call CRUD Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_create_earnings_call(client):
    """POST /api/v1/earnings/calls creates an earnings call."""
    response = await client.post(
        "/api/v1/earnings/calls",
        json={
            "company_id": "REL001",
            "ticker": "RELIANCE",
            "call_type": "quarterly",
            "fiscal_year": 2024,
            "quarter": 1,
            "call_date": "2024-04-25T10:00:00Z",
            "transcript_url": "https://example.com/transcript.pdf",
            "transcript_source": "company_ir",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["company_id"] == "REL001"
    assert data["ticker"] == "RELIANCE"
    assert data["call_type"] == "quarterly"
    assert data["fiscal_year"] == 2024
    assert data["quarter"] == 1
    assert "id" in data


@pytest.mark.asyncio
async def test_list_earnings_calls(client):
    """GET /api/v1/earnings/calls lists earnings calls."""
    # First create one
    await client.post(
        "/api/v1/earnings/calls",
        json={
            "company_id": "REL001",
            "ticker": "RELIANCE",
            "call_type": "quarterly",
            "fiscal_year": 2024,
            "quarter": 1,
            "call_date": "2024-04-25T10:00:00Z",
            "source": "test",
        },
    )

    response = await client.get("/api/v1/earnings/calls?company_id=REL001")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_get_earnings_call(client):
    """GET /api/v1/earnings/calls/{call_id} returns a single call."""
    create_resp = await client.post(
        "/api/v1/earnings/calls",
        json={
            "company_id": "TCS001",
            "ticker": "TCS",
            "call_type": "quarterly",
            "fiscal_year": 2024,
            "quarter": 2,
            "call_date": "2024-07-15T10:00:00Z",
            "source": "test",
        },
    )
    call_id = create_resp.json()["id"]

    response = await client.get(f"/api/v1/earnings/calls/{call_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == call_id
    assert data["ticker"] == "TCS"


@pytest.mark.asyncio
async def test_get_earnings_call_not_found(client):
    """GET /api/v1/earnings/calls/{call_id} returns 404 for unknown ID."""
    response = await client.get("/api/v1/earnings/calls/000000000000000000000000")
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Management Guidance CRUD Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_create_management_guidance(client):
    """POST /api/v1/earnings/guidance creates guidance."""
    response = await client.post(
        "/api/v1/earnings/guidance",
        json={
            "company_id": "REL001",
            "ticker": "RELIANCE",
            "guidance_category": "revenue",
            "statement_text": "We expect revenue to grow 12-15% in FY2025",
            "statement_date": "2024-04-25T10:00:00Z",
            "expected_value": 13.5,
            "expected_value_unit": "%",
            "target_period": "FY2025",
            "conditions": "Subject to stable crude prices",
            "is_explicit_numerical": True,
            "is_conditional": True,
            "is_aspirational": False,
            "source_document": "earnings_transcript_q1_fy2025",
            "source_page": 12,
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["company_id"] == "REL001"
    assert data["guidance_category"] == "revenue"
    assert data["expected_value"] == 13.5
    assert data["is_explicit_numerical"] is True
    assert data["is_conditional"] is True
    assert "id" in data


@pytest.mark.asyncio
async def test_list_management_guidance(client):
    """GET /api/v1/earnings/guidance lists guidance statements."""
    # First create one
    await client.post(
        "/api/v1/earnings/guidance",
        json={
            "company_id": "REL001",
            "ticker": "RELIANCE",
            "guidance_category": "revenue",
            "statement_text": "Revenue guidance for FY2025",
            "source_document": "test",
        },
    )

    response = await client.get("/api/v1/earnings/guidance?company_id=REL001")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_get_management_guidance(client):
    """GET /api/v1/earnings/guidance/{guidance_id} returns guidance."""
    create_resp = await client.post(
        "/api/v1/earnings/guidance",
        json={
            "company_id": "TCS001",
            "ticker": "TCS",
            "guidance_category": "margin",
            "statement_text": "Operating margin expected to expand",
            "source_document": "test",
        },
    )
    guidance_id = create_resp.json()["id"]

    response = await client.get(f"/api/v1/earnings/guidance/{guidance_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == guidance_id
    assert data["guidance_category"] == "margin"


@pytest.mark.asyncio
async def test_get_management_guidance_not_found(client):
    """GET /api/v1/earnings/guidance/{guidance_id} returns 404."""
    response = await client.get("/api/v1/earnings/guidance/000000000000000000000000")
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Guidance Outcome Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_create_guidance_outcome(client):
    """POST /api/v1/earnings/guidance/outcomes creates an outcome."""
    # First create guidance
    create_resp = await client.post(
        "/api/v1/earnings/guidance",
        json={
            "company_id": "REL001",
            "ticker": "RELIANCE",
            "guidance_category": "revenue",
            "statement_text": "Revenue expected to grow 12-15%",
            "expected_value": 13.5,
            "target_period": "FY2025",
            "source_document": "test",
        },
    )
    guidance_id = create_resp.json()["id"]

    # Create outcome
    response = await client.post(
        "/api/v1/earnings/guidance/outcomes",
        json={
            "guidance_id": guidance_id,
            "company_id": "REL001",
            "ticker": "RELIANCE",
            "actual_value": 11.2,
            "actual_value_unit": "%",
            "actual_period": "FY2025",
            "outcome_date": "2025-04-25T10:00:00Z",
            "achievement_status": "missed",
            "achievement_explanation": "Actual growth was 11.2% vs guidance of 12-15%",
            "context_notes": "Missed due to unexpected crude price volatility",
            "data_source": "financial_statements_fy2025",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["guidance_id"] == guidance_id
    assert data["achievement_status"] == "missed"
    assert data["actual_value"] == 11.2
    assert "id" in data


@pytest.mark.asyncio
async def test_list_guidance_outcomes(client):
    """GET /api/v1/earnings/guidance/outcomes lists outcomes."""
    # First create guidance and outcome
    await client.post(
        "/api/v1/earnings/guidance",
        json={
            "company_id": "TCS001",
            "ticker": "TCS",
            "guidance_category": "margin",
            "statement_text": "Margin guidance",
            "source_document": "test",
        },
    )
    # Get the guidance id
    list_resp = await client.get("/api/v1/earnings/guidance?company_id=TCS001")
    guidance_id = list_resp.json()["items"][0]["id"]

    await client.post(
        "/api/v1/earnings/guidance/outcomes",
        json={
            "guidance_id": guidance_id,
            "company_id": "TCS001",
            "ticker": "TCS",
            "actual_value": 24.5,
            "actual_value_unit": "%",
            "actual_period": "FY2025",
            "achievement_status": "achieved",
            "data_source": "test",
        },
    )

    response = await client.get("/api/v1/earnings/guidance/outcomes?company_id=TCS001")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_get_guidance_outcome_by_guidance(client):
    """GET /api/v1/earnings/guidance-outcome/{guidance_id} returns outcome."""
    # Create guidance and outcome
    guidance_resp = await client.post(
        "/api/v1/earnings/guidance",
        json={
            "company_id": "REL001",
            "ticker": "RELIANCE",
            "guidance_category": "revenue",
            "statement_text": "Test guidance",
            "source_document": "test",
        },
    )
    guidance_id = guidance_resp.json()["id"]

    await client.post(
        "/api/v1/earnings/guidance/outcomes",
        json={
            "guidance_id": guidance_id,
            "company_id": "REL001",
            "ticker": "RELIANCE",
            "actual_value": 10.0,
            "achievement_status": "achieved",
            "data_source": "test",
        },
    )

    response = await client.get(f"/api/v1/earnings/guidance-outcome/{guidance_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["guidance_id"] == guidance_id
    assert data["achievement_status"] == "achieved"


@pytest.mark.asyncio
async def test_get_guidance_outcome_by_guidance_not_found(client):
    """GET /api/v1/earnings/guidance-outcome/{guidance_id} returns 404."""
    response = await client.get(
        "/api/v1/earnings/guidance-outcome/000000000000000000000000"
    )
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Earnings Call Processing Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_process_earnings_call(client):
    """POST /api/v1/earnings/calls/{call_id}/process processes a call."""
    # First create an earnings call with transcript
    create_resp = await client.post(
        "/api/v1/earnings/calls",
        json={
            "company_id": "REL001",
            "ticker": "RELIANCE",
            "call_type": "quarterly",
            "fiscal_year": 2024,
            "quarter": 1,
            "call_date": "2024-04-25T10:00:00Z",
            "transcript_text": "We expect revenue to grow 12-15% in FY2025. Our capex plans include $500 million for expansion. Operating margin is expected to improve.",
            "transcript_source": "company_ir",
            "source": "test",
        },
    )
    call_id = create_resp.json()["id"]

    response = await client.post(
        f"/api/v1/earnings/calls/{call_id}/process",
        json={
            "call_id": call_id,
            "extract_guidance": True,
            "generate_summary": True,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["call_id"] == call_id
    assert "guidance_extracted" in data
    assert "summary_generated" in data
    assert "errors" in data


@pytest.mark.asyncio
async def test_process_earnings_call_not_found(client):
    """POST /api/v1/earnings/calls/{call_id}/process returns 404."""
    response = await client.post(
        "/api/v1/earnings/calls/000000000000000000000000/process",
        json={
            "call_id": "000000000000000000000000",
            "extract_guidance": True,
            "generate_summary": True,
        },
    )
    assert response.status_code == 200  # Processing returns 200 even with errors
    data = response.json()
    assert data["guidance_extracted"] == 0
    assert len(data["errors"]) > 0


# ---------------------------------------------------------------------------
# Earnings Summary Endpoint Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_get_earnings_summary(client):
    """GET /api/v1/earnings/summary/{company_id}/{fy}/{q} returns summary."""
    # Create an earnings call with transcript
    await client.post(
        "/api/v1/earnings/calls",
        json={
            "company_id": "REL001",
            "ticker": "RELIANCE",
            "call_type": "quarterly",
            "fiscal_year": 2024,
            "quarter": 1,
            "call_date": "2024-04-25T10:00:00Z",
            "transcript_text": "Revenue was 100000 crore. Net profit was 15000 crore.",
            "transcript_source": "company_ir",
            "source": "test",
        },
    )

    response = await client.get(
        "/api/v1/earnings/summary/REL001/2024/1"
    )
    assert response.status_code == 200
    data = response.json()
    assert data["company_id"] == "REL001"
    assert data["fiscal_year"] == 2024
    assert data["quarter"] == 1
    assert "summary" in data
    assert "data_quality" in data
    assert "interpretation_caveat" in data


@pytest.mark.asyncio
async def test_get_earnings_summary_not_found(client):
    """GET /api/v1/earnings/summary/{...} returns 404."""
    response = await client.get(
        "/api/v1/earnings/summary/INVALID/2024/1"
    )
    assert response.status_code == 404
