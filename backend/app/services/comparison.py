"""Stock comparison service.

Provides period-aligned comparison of financial metrics across multiple
companies. All calculations use deterministic financial engine data — no LLM
arithmetic.
"""

from typing import Any, Dict, List, Optional

from app.domain.financial.calculator import FinancialCalculator
from app.repositories import financial as financial_repo


class ComparisonService:
    """Service for comparing financial metrics across companies.

    Ensures period-aligned comparison — companies are compared on the same
    reporting periods. If companies have different reporting periods, the
    difference is clearly indicated.
    """

    @staticmethod
    async def compare_companies(
        company_ids: List[str],
        metric_names: List[str],
        period_type: Optional[str] = None,
        limit_periods: int = 5,
    ) -> Dict[str, Any]:
        """Compare multiple companies across metrics and periods.

        Args:
            company_ids: List of internal company IDs to compare.
            metric_names: List of metric names to compare.
            period_type: Filter by 'annual' or 'quarterly' (optional).
            limit_periods: Maximum number of recent periods to include.

        Returns:
            Dict with 'comparisons' (per metric, per company, per period),
            'periods' (aligned period list), 'companies' (company info),
            'metrics' (metric definitions), 'alignment_notes' (period
            alignment warnings).
        """
        from app.repositories.company import list_companies as list_companies_repo

        # Fetch company info
        companies = await list_companies_repo(limit=1000)
        # Map by company_id (the internal identifier like "REL001"), not MongoDB _id
        company_map = {c.company_id: c for c in companies}
        company_id_to_mongo_id = {c.company_id: c.id for c in companies}

        # Validate company IDs
        valid_ids = [cid for cid in company_ids if cid in company_map]
        if not valid_ids:
            return {
                "comparisons": {},
                "periods": [],
                "companies": {},
                "metrics": {},
                "alignment_notes": ["No valid companies found"],
            }

        # Fetch periods for each company
        company_periods: Dict[str, List[Any]] = {}
        all_periods: set = set()

        for cid in valid_ids:
            periods = await financial_repo.list_financial_periods(
                company_id=cid, period_type=period_type, limit=limit_periods
            )
            company_periods[cid] = periods
            for p in periods:
                all_periods.add((p.period, p.period_type, p.fiscal_year))

        # Sort periods by fiscal year descending
        sorted_periods = sorted(
            all_periods, key=lambda x: (x[2], x[1] == "annual"), reverse=True
        )[:limit_periods]

        period_labels = [p[0] for p in sorted_periods]

        # Build alignment notes
        alignment_notes = []
        for cid in valid_ids:
            company_period_labels = {p.period for p in company_periods[cid]}
            missing = [pl for pl in period_labels if pl not in company_period_labels]
            if missing:
                company = company_map[cid]
                alignment_notes.append(
                    f"{company.name} ({company.ticker}) missing data for periods: "
                    f"{', '.join(missing)}"
                )

        # Check if all companies have the same periods
        period_sets = {cid: {p.period for p in company_periods[cid]} for cid in valid_ids}
        if len(set(frozenset(s) for s in period_sets.values())) > 1:
            alignment_notes.append(
                "Companies have different reporting periods — comparison is "
                "period-aligned where data exists for both companies."
            )

        # Fetch metrics for each company/period/metric
        comparisons: Dict[str, Any] = {}

        for metric_name in metric_names:
            comparisons[metric_name] = {}
            for cid in valid_ids:
                comparisons[metric_name][cid] = {}
                for period in sorted_periods:
                    period_label = period[0]
                    # Find the period ID
                    period_id = None
                    for p in company_periods[cid]:
                        if p.period == period_label:
                            period_id = p.id
                            break

                    if period_id:
                        metric = await financial_repo.get_financial_metric(
                            company_id=cid, period_id=period_id, metric_name=metric_name
                        )
                        if metric:
                            comparisons[metric_name][cid][period_label] = {
                                "value": metric.value,
                                "unit": metric.unit,
                                "validation_status": metric.validation_status,
                                "formula": metric.formula,
                                "period_id": period_id,
                            }
                        else:
                            comparisons[metric_name][cid][period_label] = {
                                "value": None,
                                "unit": None,
                                "validation_status": "missing",
                                "formula": None,
                                "period_id": period_id,
                            }
                    else:
                        comparisons[metric_name][cid][period_label] = {
                            "value": None,
                            "unit": None,
                            "validation_status": "no_period",
                            "formula": None,
                            "period_id": None,
                        }

        # Build company info
        companies_info: Dict[str, Any] = {}
        for cid in valid_ids:
            c = company_map[cid]
            companies_info[cid] = {
                "id": c.id,
                "company_id": c.company_id,
                "name": c.name,
                "ticker": c.ticker,
                "sector": c.sector,
                "industry": c.industry,
                "exchange": c.exchange,
            }

        # Build metric definitions
        metric_definitions: Dict[str, Any] = {}
        for metric_name in metric_names:
            metric_definitions[metric_name] = {
                "name": metric_name,
                "description": ComparisonService._metric_description(metric_name),
            }

        return {
            "comparisons": comparisons,
            "periods": period_labels,
            "companies": companies_info,
            "metrics": metric_definitions,
            "alignment_notes": alignment_notes,
        }

    @staticmethod
    def _metric_description(metric_name: str) -> str:
        """Return human-readable description for a metric."""
        descriptions = {
            "revenue_growth_yoy": "Revenue Growth (YoY, %)",
            "revenue_growth_qoq": "Revenue Growth (QoQ, %)",
            "earnings_growth_yoy": "Earnings Growth (YoY, %)",
            "cagr": "CAGR (%)",
            "ebitda_margin": "EBITDA Margin (%)",
            "operating_margin": "Operating Margin (%)",
            "net_profit_margin": "Net Profit Margin (%)",
            "roe": "Return on Equity (ROE, %)",
            "roce": "Return on Capital Employed (ROCE, %)",
            "debt_to_equity": "Debt-to-Equity Ratio",
            "interest_coverage_ratio": "Interest Coverage Ratio",
            "current_ratio": "Current Ratio",
            "free_cash_flow": "Free Cash Flow (INR Cr)",
            "cash_conversion": "Cash Conversion Ratio",
            "net_interest_margin": "Net Interest Margin (NIM, %)",
            "gross_npa": "Gross NPA (%)",
            "net_npa": "Net NPA (%)",
            "casa_ratio": "CASA Ratio (%)",
            "capital_adequacy_ratio": "Capital Adequacy Ratio (CAR, %)",
            "provision_coverage_ratio": "Provision Coverage Ratio (%)",
            "credit_growth": "Credit Growth (YoY, %)",
            "deposit_growth": "Deposit Growth (YoY, %)",
        }
        return descriptions.get(metric_name, metric_name.replace("_", " ").title())

    @staticmethod
    async def get_comparison_summary(
        company_ids: List[str],
        metric_names: List[str],
        period: str,
    ) -> Dict[str, Any]:
        """Get a summary comparison for a single period across companies.

        Returns the latest available values for each metric per company,
        along with min/max/average across companies for context.
        """
        from app.repositories.company import list_companies as list_companies_repo

        companies = await list_companies_repo(limit=1000)
        company_map = {c.company_id: c for c in companies}
        valid_ids = [cid for cid in company_ids if cid in company_map]

        if not valid_ids:
            return {
                "period": period,
                "companies": {},
                "summary": {},
                "error": "No valid companies found",
            }

        # Find the period for each company
        company_period_id: Dict[str, Optional[str]] = {}
        for cid in valid_ids:
            periods = await financial_repo.list_financial_periods(
                company_id=cid, limit=10
            )
            period_id = None
            for p in periods:
                if p.period == period:
                    period_id = p.id
                    break
            company_period_id[cid] = period_id

        # Fetch metrics
        company_values: Dict[str, Dict[str, Any]] = {}
        for cid in valid_ids:
            company_values[cid] = {}
            period_id = company_period_id[cid]
            if period_id:
                for metric_name in metric_names:
                    metric = await financial_repo.get_financial_metric(
                        company_id=cid, period_id=period_id, metric_name=metric_name
                    )
                    if metric:
                        company_values[cid][metric_name] = {
                            "value": metric.value,
                            "unit": metric.unit,
                            "validation_status": metric.validation_status,
                        }

        # Build summary statistics
        summary: Dict[str, Any] = {}
        for metric_name in metric_names:
            values = [
                cv[metric_name]["value"]
                for cv in company_values.values()
                if metric_name in cv and cv[metric_name]["value"] is not None
            ]
            if values:
                summary[metric_name] = {
                    "min": min(values),
                    "max": max(values),
                    "average": sum(values) / len(values),
                    "count": len(values),
                    "unit": company_values[valid_ids[0]][metric_name]["unit"]
                    if valid_ids[0] in company_values
                    and metric_name in company_values[valid_ids[0]]
                    else None,
                }

        companies_info: Dict[str, Any] = {}
        for cid in valid_ids:
            c = company_map[cid]
            companies_info[cid] = {
                "id": c.id,
                "company_id": c.company_id,
                "name": c.name,
                "ticker": c.ticker,
                "sector": c.sector,
                "industry": c.industry,
            }

        return {
            "period": period,
            "companies": companies_info,
            "values": company_values,
            "summary": summary,
        }
