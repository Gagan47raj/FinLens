"""Financial engine service.

Integrates the deterministic FinancialCalculator with database repositories.
Fetches raw financial data, runs calculations, and stores results as
financial_metrics records. The LLM is never involved in arithmetic.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.domain.financial.calculator import FinancialCalculator
from app.domain.financial._helpers import INSUFFICIENT_DATA, VERIFIED
from app.repositories import financial as financial_repo


class FinancialEngineService:
    """Service for deterministic financial calculations.

    Coordinates between the calculator (pure logic) and repositories
    (database access). All arithmetic is done by the calculator; this
    service only handles data fetching and result storage.
    """

    @staticmethod
    async def calculate_metric_for_period(
        company_id: str,
        period_id: str,
        metric_name: str,
        financial_data: Dict[str, Any],
        sector: Optional[str] = None,
        industry: Optional[str] = None,
        source_refs: Optional[List[str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """Calculate a single metric for a company/period and store it.

        Args:
            company_id: Internal company identifier.
            period_id: Financial period identifier.
            metric_name: Name of the metric to calculate.
            financial_data: Raw financial line item values.
            sector: Company sector (for bank classification).
            industry: Company industry.
            source_refs: Source references.

        Returns:
            Calculation result dict, or None if metric not found.
        """
        # Calculate all applicable metrics
        all_results = FinancialCalculator.calculate_all_metrics(
            financial_data, sector=sector, industry=industry, source_refs=source_refs
        )

        # Find the requested metric
        result = None
        for r in all_results:
            if r["metric_name"] == metric_name:
                result = r
                break

        if result is None:
            return None

        # Store the metric in the database
        metric_doc = {
            "company_id": company_id,
            "period_id": period_id,
            "metric_name": result["metric_name"],
            "value": result["value"],
            "unit": result["unit"],
            "formula": result["formula"],
            "input_values": result["input_values"],
            "reporting_periods": result["reporting_periods"],
            "validation_status": result["validation_status"],
            "source": "financial_engine",
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }

        try:
            created = await financial_repo.create_financial_metric(metric_doc)
            return {
                "id": created.id,
                "company_id": created.company_id,
                "period_id": created.period_id,
                "metric_name": created.metric_name,
                "value": created.value,
                "unit": created.unit,
                "formula": created.formula,
                "input_values": created.input_values,
                "reporting_periods": created.reporting_periods,
                "validation_status": created.validation_status,
                "source": created.source,
            }
        except Exception:
            # If store fails, still return the calculated result
            return result

    @staticmethod
    async def calculate_all_metrics_for_period(
        company_id: str,
        period_id: str,
        financial_data: Dict[str, Any],
        sector: Optional[str] = None,
        industry: Optional[str] = None,
        source_refs: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Calculate all applicable metrics for a company/period.

        Returns a list of calculation result dicts. Each includes formula,
        inputs, periods, units, validation status, and source references.
        """
        results = FinancialCalculator.calculate_all_metrics(
            financial_data, sector=sector, industry=industry, source_refs=source_refs
        )

        # Store each metric
        stored_results = []
        now = datetime.now(timezone.utc)
        for r in results:
            metric_doc = {
                "company_id": company_id,
                "period_id": period_id,
                "metric_name": r["metric_name"],
                "value": r["value"],
                "unit": r["unit"],
                "formula": r["formula"],
                "input_values": r["input_values"],
                "reporting_periods": r["reporting_periods"],
                "validation_status": r["validation_status"],
                "source": "financial_engine",
                "created_at": now,
                "updated_at": now,
            }
            try:
                created = await financial_repo.create_financial_metric(metric_doc)
                stored_results.append(
                    {
                        "id": created.id,
                        "company_id": created.company_id,
                        "period_id": created.period_id,
                        "metric_name": created.metric_name,
                        "value": created.value,
                        "unit": created.unit,
                        "formula": created.formula,
                        "input_values": created.input_values,
                        "reporting_periods": created.reporting_periods,
                        "validation_status": created.validation_status,
                        "source": created.source,
                    }
                )
            except Exception:
                stored_results.append(r)

        return stored_results

    @staticmethod
    def calculate_metric_only(
        metric_name: str,
        financial_data: Dict[str, Any],
        sector: Optional[str] = None,
        industry: Optional[str] = None,
        source_refs: Optional[List[str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """Calculate a single metric without storing it.

        Useful for read-only calculation requests where the result should
        not be persisted.
        """
        all_results = FinancialCalculator.calculate_all_metrics(
            financial_data, sector=sector, industry=industry, source_refs=source_refs
        )

        for r in all_results:
            if r["metric_name"] == metric_name:
                return r
        return None
