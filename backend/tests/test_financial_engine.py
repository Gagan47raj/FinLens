"""Tests for the deterministic financial calculation engine."""

import pytest


# ------------------------------------------------------------------
# Helper calculation tests (no database needed)
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_revenue_growth_yoy():
    """Year-over-year revenue growth calculation."""
    from app.domain.financial.calculator import FinancialCalculator

    result = FinancialCalculator.revenue_growth_yoy(
        current_revenue=100000,
        previous_revenue=80000,
        current_period="FY2024",
        previous_period="FY2023",
    )
    assert result["metric_name"] == "revenue_growth_yoy"
    assert result["value"] == 25.0  # (100000-80000)/80000 * 100
    assert result["unit"] == "PERCENT"
    assert result["validation_status"] == "verified"
    assert result["formula"] == "((current_revenue - previous_revenue) / previous_revenue) * 100"


@pytest.mark.asyncio
async def test_revenue_growth_yoy_missing_data():
    """Missing data returns insufficient_data status."""
    from app.domain.financial.calculator import FinancialCalculator

    result = FinancialCalculator.revenue_growth_yoy(
        current_revenue=None,
        previous_revenue=80000,
        current_period="FY2024",
        previous_period="FY2023",
    )
    assert result["value"] is None
    assert result["validation_status"] == "insufficient_data"


@pytest.mark.asyncio
async def test_revenue_growth_yoy_zero_denominator():
    """Zero previous revenue returns None value."""
    from app.domain.financial.calculator import FinancialCalculator

    result = FinancialCalculator.revenue_growth_yoy(
        current_revenue=100000,
        previous_revenue=0,
        current_period="FY2024",
        previous_period="FY2023",
    )
    assert result["value"] is None
    assert result["validation_status"] == "insufficient_data"


@pytest.mark.asyncio
async def test_cagr():
    """Compound Annual Growth Rate calculation."""
    from app.domain.financial.calculator import FinancialCalculator

    result = FinancialCalculator.cagr_metric(
        beginning_value=100,
        ending_value=161,
        num_periods=3,
        beginning_period="FY2021",
        ending_period="FY2024",
    )
    assert result["metric_name"] == "cagr"
    assert result["value"] is not None
    # (161/100)^(1/3) - 1 ≈ 0.1717 → 17.17%
    assert abs(result["value"] - 17.17) < 0.5
    assert result["unit"] == "PERCENT"


@pytest.mark.asyncio
async def test_net_profit_margin():
    """Net profit margin calculation."""
    from app.domain.financial.calculator import FinancialCalculator

    result = FinancialCalculator.net_profit_margin(
        net_profit=15000,
        revenue=100000,
        period="FY2024",
    )
    assert result["metric_name"] == "net_profit_margin"
    assert result["value"] == 15.0  # 15000/100000 * 100
    assert result["validation_status"] == "verified"


@pytest.mark.asyncio
async def test_roe():
    """Return on Equity calculation."""
    from app.domain.financial.calculator import FinancialCalculator

    result = FinancialCalculator.roe(
        net_profit=15000,
        shareholders_equity=100000,
        period="FY2024",
    )
    assert result["metric_name"] == "roe"
    assert result["value"] == 15.0


@pytest.mark.asyncio
async def test_debt_to_equity():
    """Debt-to-Equity ratio calculation."""
    from app.domain.financial.calculator import FinancialCalculator

    result = FinancialCalculator.debt_to_equity(
        total_debt=50000,
        shareholders_equity=100000,
        period="FY2024",
    )
    assert result["metric_name"] == "debt_to_equity"
    assert result["value"] == 0.5
    assert result["unit"] == "RATIO"


@pytest.mark.asyncio
async def test_free_cash_flow():
    """Free Cash Flow calculation."""
    from app.domain.financial.calculator import FinancialCalculator

    result = FinancialCalculator.free_cash_flow(
        operating_cash_flow=18000,
        capital_expenditure=12000,
        period="FY2024",
    )
    assert result["metric_name"] == "free_cash_flow"
    assert result["value"] == 6000.0
    assert result["unit"] == "INR_CR"


@pytest.mark.asyncio
async def test_is_bank_classification():
    """Bank vs industrial classification."""
    from app.domain.financial.calculator import FinancialCalculator

    assert FinancialCalculator.is_bank("Financials", "Banking") is True
    assert FinancialCalculator.is_bank("Energy", "Oil & Gas") is False
    assert FinancialCalculator.is_bank(None, None) is False


@pytest.mark.asyncio
async def test_calculate_all_metrics_industrial():
    """All metrics for an industrial company (no bank metrics)."""
    from app.domain.financial.calculator import FinancialCalculator

    data = {
        "revenue_from_operations": 100000,
        "net_profit": 15000,
        "ebitda": 25000,
        "operating_profit": 20000,
        "total_debt": 50000,
        "shareholders_equity": 100000,
        "ebit": 20000,
        "capital_employed": 150000,
        "interest_expense": 2000,
        "current_assets": 40000,
        "current_liabilities": 20000,
        "operating_cash_flow": 18000,
        "capital_expenditure": 12000,
        "period": "FY2024",
    }

    results = FinancialCalculator.calculate_all_metrics(
        data, sector="Energy", industry="Oil & Gas"
    )

    metric_names = [r["metric_name"] for r in results]
    assert "revenue_growth_yoy" in metric_names
    assert "net_profit_margin" in metric_names
    assert "roe" in metric_names
    assert "free_cash_flow" in metric_names

    # Bank-specific metrics should NOT be present
    assert "net_interest_margin" not in metric_names
    assert "gross_npa" not in metric_names


@pytest.mark.asyncio
async def test_calculate_all_metrics_bank():
    """All metrics for a bank (includes bank-specific metrics)."""
    from app.domain.financial.calculator import FinancialCalculator

    data = {
        "revenue_from_operations": 50000,
        "net_profit": 8000,
        "period": "FY2024",
        "net_interest_income": 12000,
        "average_earning_assets": 200000,
        "gross_npa_amount": 5000,
        "gross_advances": 500000,
        "net_npa_amount": 2000,
        "net_advances": 480000,
        "casa_deposits": 300000,
        "total_deposits": 500000,
        "tier1_capital": 30000,
        "tier2_capital": 5000,
        "risk_weighted_assets": 200000,
        "provisions": 4000,
        "credit": 520000,
        "previous_credit": 500000,
        "deposits": 500000,
        "previous_deposits": 480000,
    }

    results = FinancialCalculator.calculate_all_metrics(
        data, sector="Financials", industry="Banking"
    )

    metric_names = [r["metric_name"] for r in results]
    assert "net_interest_margin" in metric_names
    assert "gross_npa" in metric_names
    assert "casa_ratio" in metric_names
    assert "credit_growth" in metric_names
    assert "deposit_growth" in metric_names


# ------------------------------------------------------------------
# API endpoint tests (need database)
# ------------------------------------------------------------------

@pytest.mark.asyncio
async def test_calculate_metric_api(client):
    """POST /api/v1/financial/calculate/{metric_name} endpoint."""
    response = await client.post(
        "/api/v1/financial/calculate/net_profit_margin",
        json={
            "net_profit": 15000,
            "revenue_from_operations": 100000,
            "sector": "Energy",
            "industry": "Oil & Gas",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["metric_name"] == "net_profit_margin"
    assert data["value"] == 15.0
    assert data["validation_status"] == "verified"


@pytest.mark.asyncio
async def test_calculate_metric_unknown(client):
    """Unknown metric returns 400."""
    response = await client.post(
        "/api/v1/financial/calculate/nonexistent_metric",
        json={"some_value": 1},
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_calculate_all_metrics_api(client):
    """POST /api/v1/financial/calculate-all endpoint."""
    response = await client.post(
        "/api/v1/financial/calculate-all",
        json={
            "net_profit": 15000,
            "revenue_from_operations": 100000,
            "sector": "Energy",
            "industry": "Oil & Gas",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    metric_names = [r["metric_name"] for r in data]
    assert "net_profit_margin" in metric_names


@pytest.mark.asyncio
async def test_calculate_and_store_metric(client):
    """POST /api/v1/financial/calculate-and-store/... endpoint."""
    # Create a period first
    period_resp = await client.post("/api/v1/financial/periods", json={
        "company_id": "REL001",
        "period": "FY2024",
        "period_type": "annual",
        "fiscal_year": 2024,
        "start_date": "2023-04-01T00:00:00Z",
        "end_date": "2024-03-31T00:00:00Z",
        "source": "test",
    })
    period_id = period_resp.json()["id"]

    response = await client.post(
        f"/api/v1/financial/calculate-and-store/REL001/{period_id}/roe",
        json={
            "net_profit": 15000,
            "shareholders_equity": 100000,
            "sector": "Energy",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["metric_name"] == "roe"
    assert data["value"] == 15.0
