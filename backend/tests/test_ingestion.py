"""Tests for data ingestion endpoints and pipeline."""

import pytest


@pytest.mark.asyncio
async def test_list_sources(client):
    """GET /api/v1/ingestion/sources returns registered adapters."""
    response = await client.get("/api/v1/ingestion/sources")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    sources = {item["source"] for item in data}
    assert "sample" in sources


@pytest.mark.asyncio
async def test_run_ingestion_sample(client):
    """POST /api/v1/ingestion/run with sample source creates and runs a job."""
    response = await client.post(
        "/api/v1/ingestion/run",
        json={"source": "sample", "company_ticker": "RELIANCE"},
    )
    assert response.status_code == 201
    data = response.json()
    assert "job_id" in data
    assert data["status"] in ("completed", "failed")
    assert "records_processed" in data


@pytest.mark.asyncio
async def test_run_ingestion_unknown_source(client):
    """POST /api/v1/ingestion/run with unknown source returns 400."""
    response = await client.post(
        "/api/v1/ingestion/run",
        json={"source": "nonexistent_source"},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_list_ingestion_jobs(client):
    """GET /api/v1/ingestion/jobs returns paginated jobs."""
    # Create a job first
    await client.post(
        "/api/v1/ingestion/run",
        json={"source": "sample", "company_ticker": "RELIANCE"},
    )

    response = await client.get("/api/v1/ingestion/jobs")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_get_ingestion_job(client):
    """GET /api/v1/ingestion/jobs/{job_id} returns a single job."""
    create_resp = await client.post(
        "/api/v1/ingestion/run",
        json={"source": "sample", "company_ticker": "TCS"},
    )
    job_id = create_resp.json()["job_id"]

    response = await client.get(f"/api/v1/ingestion/jobs/{job_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == job_id
    assert data["source"] == "sample"
    assert data["company_ticker"] == "TCS"


@pytest.mark.asyncio
async def test_get_ingestion_job_not_found(client):
    """GET /api/v1/ingestion/jobs/{job_id} returns 404 for unknown job."""
    response = await client.get("/api/v1/ingestion/jobs/000000000000000000000000")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_ingestion_seed_pipeline_integration(client):
    """Full integration: seed companies, run ingestion, verify financial data."""
    # Seed companies
    await client.post("/api/v1/companies/seed")

    # Run ingestion for all companies
    response = await client.post(
        "/api/v1/ingestion/run",
        json={"source": "sample"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["records_processed"] > 0

    # Verify financial periods were created
    resp = await client.get("/api/v1/financial/periods?company_id=REL001")
    assert resp.status_code == 200
    periods = resp.json()
    assert periods["total"] >= 1

    # Verify statements were created
    period_id = periods["items"][0]["id"]
    resp = await client.get(
        f"/api/v1/financial/statements?company_id=REL001&period_id={period_id}"
    )
    assert resp.status_code == 200
    statements = resp.json()
    assert statements["total"] >= 1
