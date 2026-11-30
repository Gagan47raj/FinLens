"""Tests for stock comparison endpoints."""

import pytest


@pytest.mark.asyncio
async def test_list_comparison_metrics(client):
    """GET /api/v1/comparison/metrics returns available metrics."""
    response = await client.get("/api/v1/comparison/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "metrics" in data
    assert "count" in data
    assert data["count"] > 0

    metric_names = [m["name"] for m in data["metrics"]]
    assert "revenue_growth_yoy" in metric_names
    assert "net_profit_margin" in metric_names
    assert "roe" in metric_names
    assert "debt_to_equity" in metric_names

    # Each metric has name and description
    for m in data["metrics"]:
        assert "name" in m
        assert "description" in m


@pytest.mark.asyncio
async def test_compare_companies_no_data(client):
    """POST /api/v1/comparison with no financial data returns empty results."""
    response = await client.post(
        "/api/v1/comparison",
        json={
            "company_ids": ["REL001", "TCS001"],
            "metric_names": ["revenue_growth_yoy", "net_profit_margin"],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "comparisons" in data
    assert "periods" in data
    assert "companies" in data
    assert "metrics" in data
    assert "alignment_notes" in data


@pytest.mark.asyncio
async def test_compare_companies_with_data(client):
    """POST /api/v1/comparison with seeded financial data."""
    # Seed companies first
    await client.post("/api/v1/companies/seed")

    # Create financial periods and statements for REL001 and TCS001
    from datetime import datetime

    # Create periods for both companies
    for company_id in ["REL001", "TCS001"]:
        # FY2024 period
        period_resp = await client.post("/api/v1/financial/periods", json={
            "company_id": company_id,
            "period": "FY2024",
            "period_type": "annual",
            "fiscal_year": 2024,
            "start_date": "2023-04-01T00:00:00Z",
            "end_date": "2024-03-31T00:00:00Z",
            "source": "test",
        })
        assert period_resp.status_code == 201
        period_id = period_resp.json()["id"]

        # Add statement line items
        for line_item, value, stmt_type in [
            ("revenue_from_operations", 100000, "profit_and_loss"),
            ("net_profit", 15000, "profit_and_loss"),
            ("ebitda", 25000, "profit_and_loss"),
            ("shareholders_equity", 100000, "balance_sheet"),
            ("total_debt", 50000, "balance_sheet"),
        ]:
            stmt_resp = await client.post("/api/v1/financial/statements", json={
                "company_id": company_id,
                "period_id": period_id,
                "line_item": line_item,
                "value": float(value),
                "unit": "INR_CR",
                "statement_type": stmt_type,
                "source": "test",
            })
            assert stmt_resp.status_code == 201

        # Calculate and store metrics
        for metric_name in ["net_profit_margin", "roe", "debt_to_equity"]:
            calc_resp = await client.post(
                f"/api/v1/financial/calculate-and-store/{company_id}/{period_id}/{metric_name}",
                json={
                    "net_profit": 15000,
                    "revenue_from_operations": 100000,
                    "shareholders_equity": 100000,
                    "total_debt": 50000,
                },
            )
            assert calc_resp.status_code == 200

    # Now compare
    response = await client.post(
        "/api/v1/comparison",
        json={
            "company_ids": ["REL001", "TCS001"],
            "metric_names": ["net_profit_margin", "roe", "debt_to_equity"],
            "period_type": "annual",
            "limit_periods": 5,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "comparisons" in data
    assert "periods" in data
    assert "companies" in data
    assert "metrics" in data
    assert "alignment_notes" in data

    # Check metrics are present
    assert "net_profit_margin" in data["comparisons"]
    assert "roe" in data["comparisons"]
    assert "debt_to_equity" in data["comparisons"]

    # Check companies are present
    assert "REL001" in data["companies"]
    assert "TCS001" in data["companies"]

    # Check periods
    assert "FY2024" in data["periods"]


@pytest.mark.asyncio
async def test_compare_companies_invalid_id(client):
    """POST /api/v1/comparison with invalid company ID."""
    response = await client.post(
        "/api/v1/comparison",
        json={
            "company_ids": ["INVALID_ID"],
            "metric_names": ["roe"],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "alignment_notes" in data
    assert "No valid companies found" in data["alignment_notes"]


@pytest.mark.asyncio
async def test_comparison_summary(client):
    """POST /api/v1/comparison/summary returns single-period summary."""
    # Seed companies and create data
    await client.post("/api/v1/companies/seed")

    for company_id in ["REL001", "TCS001"]:
        period_resp = await client.post("/api/v1/financial/periods", json={
            "company_id": company_id,
            "period": "FY2024",
            "period_type": "annual",
            "fiscal_year": 2024,
            "start_date": "2023-04-01T00:00:00Z",
            "end_date": "2024-03-31T00:00:00Z",
            "source": "test",
        })
        period_id = period_resp.json()["id"]

        await client.post("/api/v1/financial/statements", json={
            "company_id": company_id,
            "period_id": period_id,
            "line_item": "net_profit",
            "value": 15000.0,
            "unit": "INR_CR",
            "statement_type": "profit_and_loss",
            "source": "test",
        })
        await client.post("/api/v1/financial/statements", json={
            "company_id": company_id,
            "period_id": period_id,
            "line_item": "revenue_from_operations",
            "value": 100000.0,
            "unit": "INR_CR",
            "statement_type": "profit_and_loss",
            "source": "test",
        })
        await client.post("/api/v1/financial/statements", json={
            "company_id": company_id,
            "period_id": period_id,
            "line_item": "shareholders_equity",
            "value": 100000.0,
            "unit": "INR_CR",
            "statement_type": "balance_sheet",
            "source": "test",
        })

        await client.post(
            f"/api/v1/financial/calculate-and-store/{company_id}/{period_id}/net_profit_margin",
            json={
                "net_profit": 15000,
                "revenue_from_operations": 100000,
            },
        )

    response = await client.post(
        "/api/v1/comparison/summary",
        json={
            "company_ids": ["REL001", "TCS001"],
            "metric_names": ["net_profit_margin"],
            "period": "FY2024",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["period"] == "FY2024"
    assert "companies" in data
    assert "values" in data
    assert "summary" in data

    # Summary should have min/max/average
    if "net_profit_margin" in data["summary"]:
        sm = data["summary"]["net_profit_margin"]
        assert "min" in sm
        assert "max" in sm
        assert "average" in sm


@pytest.mark.asyncio
async def test_comparison_summary_no_data(client):
    """POST /api/v1/comparison/summary with no data."""
    response = await client.post(
        "/api/v1/comparison/summary",
        json={
            "company_ids": ["REL001"],
            "metric_names": ["roe"],
            "period": "FY2024",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["period"] == "FY2024"
