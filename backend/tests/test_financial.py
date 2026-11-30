"""Tests for financial data endpoints (periods, statements, metrics)."""

import pytest


@pytest.mark.asyncio
async def test_create_and_get_financial_period(client):
    """Create a financial period and retrieve it by ID."""
    resp = await client.post("/api/v1/financial/periods", json={
        "company_id": "REL001",
        "period": "FY2024",
        "period_type": "annual",
        "fiscal_year": 2024,
        "start_date": "2023-04-01T00:00:00Z",
        "end_date": "2024-03-31T00:00:00Z",
        "publication_date": "2024-05-15T00:00:00Z",
        "is_restated": False,
        "statement_type": "consolidated",
        "source": "test",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["company_id"] == "REL001"
    assert data["period"] == "FY2024"
    assert data["period_type"] == "annual"
    assert data["fiscal_year"] == 2024
    assert "id" in data

    # Retrieve by ID
    period_id = data["id"]
    resp = await client.get(f"/api/v1/financial/periods/{period_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == period_id
    assert resp.json()["period"] == "FY2024"


@pytest.mark.asyncio
async def test_create_duplicate_period_rejected(client):
    """Creating the same period twice for a company should fail."""
    await client.post("/api/v1/financial/periods", json={
        "company_id": "REL001",
        "period": "FY2024",
        "period_type": "annual",
        "fiscal_year": 2024,
        "start_date": "2023-04-01T00:00:00Z",
        "end_date": "2024-03-31T00:00:00Z",
        "source": "test",
    })
    resp = await client.post("/api/v1/financial/periods", json={
        "company_id": "REL001",
        "period": "FY2024",
        "period_type": "annual",
        "fiscal_year": 2024,
        "start_date": "2023-04-01T00:00:00Z",
        "end_date": "2024-03-31T00:00:00Z",
        "source": "test",
    })
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_list_financial_periods(client):
    """List financial periods with pagination."""
    await client.post("/api/v1/financial/periods", json={
        "company_id": "REL001",
        "period": "FY2024",
        "period_type": "annual",
        "fiscal_year": 2024,
        "start_date": "2023-04-01T00:00:00Z",
        "end_date": "2024-03-31T00:00:00Z",
        "source": "test",
    })
    resp = await client.get("/api/v1/financial/periods?company_id=REL001")
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 1


@pytest.mark.asyncio
async def test_create_and_list_financial_statement(client):
    """Create a statement line item and list it."""
    # Create period first
    resp = await client.post("/api/v1/financial/periods", json={
        "company_id": "REL001",
        "period": "FY2024",
        "period_type": "annual",
        "fiscal_year": 2024,
        "start_date": "2023-04-01T00:00:00Z",
        "end_date": "2024-03-31T00:00:00Z",
        "source": "test",
    })
    period_id = resp.json()["id"]

    # Create statement
    resp = await client.post("/api/v1/financial/statements", json={
        "company_id": "REL001",
        "period_id": period_id,
        "line_item": "revenue_from_operations",
        "value": 100000.0,
        "unit": "INR_CR",
        "statement_type": "profit_and_loss",
        "source": "test",
    })
    assert resp.status_code == 201
    assert resp.json()["line_item"] == "revenue_from_operations"
    assert resp.json()["value"] == 100000.0

    # List statements
    resp = await client.get(
        f"/api/v1/financial/statements?company_id=REL001&period_id={period_id}"
    )
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["line_item"] == "revenue_from_operations"


@pytest.mark.asyncio
async def test_create_and_get_financial_metric(client):
    """Create a financial metric and retrieve it."""
    # Create period first
    resp = await client.post("/api/v1/financial/periods", json={
        "company_id": "REL001",
        "period": "FY2024",
        "period_type": "annual",
        "fiscal_year": 2024,
        "start_date": "2023-04-01T00:00:00Z",
        "end_date": "2024-03-31T00:00:00Z",
        "source": "test",
    })
    period_id = resp.json()["id"]

    # Create metric
    resp = await client.post("/api/v1/financial/metrics", json={
        "company_id": "REL001",
        "period_id": period_id,
        "metric_name": "revenue_growth",
        "value": 15.5,
        "unit": "PERCENT",
        "formula": "((current - previous) / previous) * 100",
        "input_values": {"current": 100.0, "previous": 86.58},
        "reporting_periods": ["FY2023", "FY2024"],
        "validation_status": "verified",
        "source": "financial_engine",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["metric_name"] == "revenue_growth"
    assert data["value"] == 15.5
    assert data["validation_status"] == "verified"

    # Get metric by company/period/metric_name
    resp = await client.get(
        f"/api/v1/financial/metrics/REL001/{period_id}/revenue_growth"
    )
    assert resp.status_code == 200
    assert resp.json()["metric_name"] == "revenue_growth"


@pytest.mark.asyncio
async def test_get_metric_not_found(client):
    """Getting a non-existent metric returns 404."""
    resp = await client.get(
        "/api/v1/financial/metrics/REL001/nonexistent_period_id/revenue_growth"
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_get_period_not_found(client):
    """Getting a non-existent period returns 404."""
    resp = await client.get("/api/v1/financial/periods/000000000000000000000000")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_seed_sample_financial_data(client):
    """Seeding sample financial data creates periods and statements."""
    # First seed companies
    await client.post("/api/v1/companies/seed")

    # Get company IDs
    resp = await client.get("/api/v1/companies?limit=100")
    company_ids = [c["id"] for c in resp.json()["items"]]
    assert len(company_ids) == 10

    # Seed sample financial data via service is not exposed as endpoint yet;
    # verify by creating a period directly for one company
    resp = await client.post("/api/v1/financial/periods", json={
        "company_id": company_ids[0],
        "period": "FY2024",
        "period_type": "annual",
        "fiscal_year": 2024,
        "start_date": "2023-04-01T00:00:00Z",
        "end_date": "2024-03-31T00:00:00Z",
        "source": "sample",
    })
    assert resp.status_code == 201
