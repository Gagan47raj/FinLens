"""Financial data service.

Coordinates repository calls for financial periods, statement line items,
and computed metrics. Business logic for deterministic calculations lives
here (the full financial calculation engine is implemented in Phase 4).
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.repositories import financial as financial_repo
from app.schemas.financial import (
    FinancialMetricCreate,
    FinancialPeriodCreate,
    FinancialStatementCreate,
)


class FinancialService:
    """Service for financial data operations."""

    # ---- Financial Periods ----

    @staticmethod
    async def create_period(data: FinancialPeriodCreate) -> Dict[str, Any]:
        # Check for duplicate period for this company
        existing = await financial_repo.list_financial_periods(
            company_id=data.company_id, limit=100
        )
        for p in existing:
            if p.period == data.period:
                raise ValueError(
                    f"Financial period '{data.period}' already exists for company '{data.company_id}'"
                )
        return await FinancialService._create_period_raw(data.model_dump())

    @staticmethod
    async def _create_period_raw(period_data: Dict[str, Any]) -> Dict[str, Any]:
        period_data["created_at"] = datetime.now(timezone.utc)
        period_data["updated_at"] = datetime.now(timezone.utc)
        created = await financial_repo.create_financial_period(period_data)
        return {
            "id": created.id,
            "company_id": created.company_id,
            "period": created.period,
            "period_type": created.period_type,
            "fiscal_year": created.fiscal_year,
            "quarter": created.quarter,
            "start_date": created.start_date.isoformat(),
            "end_date": created.end_date.isoformat(),
            "publication_date": created.publication_date.isoformat()
            if created.publication_date
            else None,
            "is_restated": created.is_restated,
            "statement_type": created.statement_type,
            "source": created.source,
        }

    @staticmethod
    async def list_periods(
        company_id: Optional[str] = None,
        period_type: Optional[str] = None,
        fiscal_year: Optional[int] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> Dict[str, Any]:
        periods = await financial_repo.list_financial_periods(
            company_id=company_id,
            period_type=period_type,
            fiscal_year=fiscal_year,
            skip=skip,
            limit=limit,
        )
        total = await financial_repo.count_financial_periods(
            company_id=company_id, period_type=period_type, fiscal_year=fiscal_year
        )
        pages = (total + limit - 1) // limit if total else 0
        return {
            "items": [
                {
                    "id": p.id,
                    "company_id": p.company_id,
                    "period": p.period,
                    "period_type": p.period_type,
                    "fiscal_year": p.fiscal_year,
                    "quarter": p.quarter,
                    "start_date": p.start_date.isoformat(),
                    "end_date": p.end_date.isoformat(),
                    "publication_date": p.publication_date.isoformat()
                    if p.publication_date
                    else None,
                    "is_restated": p.is_restated,
                    "statement_type": p.statement_type,
                    "source": p.source,
                }
                for p in periods
            ],
            "total": total,
            "page": skip // limit + 1 if limit else 1,
            "page_size": limit,
            "pages": pages,
        }

    @staticmethod
    async def get_period(period_id: str) -> Optional[Dict[str, Any]]:
        from bson import ObjectId

        period = await financial_repo.get_financial_period_by_id(period_id)
        if period is None:
            return None
        return {
            "id": period.id,
            "company_id": period.company_id,
            "period": period.period,
            "period_type": period.period_type,
            "fiscal_year": period.fiscal_year,
            "quarter": period.quarter,
            "start_date": period.start_date.isoformat(),
            "end_date": period.end_date.isoformat(),
            "publication_date": period.publication_date.isoformat()
            if period.publication_date
            else None,
            "is_restated": period.is_restated,
            "statement_type": period.statement_type,
            "source": period.source,
        }

    # ---- Financial Statements ----

    @staticmethod
    async def create_statement(data: FinancialStatementCreate) -> Dict[str, Any]:
        statement_data = {
            **data.model_dump(),
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }
        created = await financial_repo.create_financial_statement(statement_data)
        return {
            "id": created.id,
            "company_id": created.company_id,
            "period_id": created.period_id,
            "line_item": created.line_item,
            "value": created.value,
            "unit": created.unit,
            "statement_type": created.statement_type,
            "source": created.source,
            "publication_date": created.publication_date.isoformat()
            if created.publication_date
            else None,
        }

    @staticmethod
    async def list_statements(
        company_id: Optional[str] = None,
        period_id: Optional[str] = None,
        statement_type: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Dict[str, Any]:
        statements = await financial_repo.list_financial_statements(
            company_id=company_id,
            period_id=period_id,
            statement_type=statement_type,
            skip=skip,
            limit=limit,
        )
        total = await financial_repo.count_financial_statements(
            company_id=company_id, period_id=period_id, statement_type=statement_type
        )
        pages = (total + limit - 1) // limit if total else 0
        return {
            "items": [
                {
                    "id": s.id,
                    "company_id": s.company_id,
                    "period_id": s.period_id,
                    "line_item": s.line_item,
                    "value": s.value,
                    "unit": s.unit,
                    "statement_type": s.statement_type,
                    "source": s.source,
                }
                for s in statements
            ],
            "total": total,
            "page": skip // limit + 1 if limit else 1,
            "page_size": limit,
            "pages": pages,
        }

    @staticmethod
    async def get_statement_value(
        company_id: str, period_id: str, line_item: str
    ) -> Optional[float]:
        return await financial_repo.get_financial_statement_value(
            company_id, period_id, line_item
        )

    # ---- Financial Metrics ----

    @staticmethod
    async def create_metric(data: FinancialMetricCreate) -> Dict[str, Any]:
        metric_data = {
            **data.model_dump(),
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }
        created = await financial_repo.create_financial_metric(metric_data)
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

    @staticmethod
    async def list_metrics(
        company_id: Optional[str] = None,
        period_id: Optional[str] = None,
        metric_name: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> Dict[str, Any]:
        metrics = await financial_repo.list_financial_metrics(
            company_id=company_id,
            period_id=period_id,
            metric_name=metric_name,
            skip=skip,
            limit=limit,
        )
        total = await financial_repo.count_financial_metrics(
            company_id=company_id, period_id=period_id, metric_name=metric_name
        )
        pages = (total + limit - 1) // limit if total else 0
        return {
            "items": [
                {
                    "id": m.id,
                    "company_id": m.company_id,
                    "period_id": m.period_id,
                    "metric_name": m.metric_name,
                    "value": m.value,
                    "unit": m.unit,
                    "formula": m.formula,
                    "input_values": m.input_values,
                    "reporting_periods": m.reporting_periods,
                    "validation_status": m.validation_status,
                    "source": m.source,
                }
                for m in metrics
            ],
            "total": total,
            "page": skip // limit + 1 if limit else 1,
            "page_size": limit,
            "pages": pages,
        }

    @staticmethod
    async def get_metric(
        company_id: str, period_id: str, metric_name: str
    ) -> Optional[Dict[str, Any]]:
        metric = await financial_repo.get_financial_metric(
            company_id, period_id, metric_name
        )
        if metric is None:
            return None
        return {
            "id": metric.id,
            "company_id": metric.company_id,
            "period_id": metric.period_id,
            "metric_name": metric.metric_name,
            "value": metric.value,
            "unit": metric.unit,
            "formula": metric.formula,
            "input_values": metric.input_values,
            "reporting_periods": metric.reporting_periods,
            "validation_status": metric.validation_status,
            "source": metric.source,
        }

    # ---- Seeding sample data ----

    @staticmethod
    async def seed_sample_financial_data(company_ids: List[str]) -> Dict[str, int]:
        """Seed sample financial periods and statements for the given companies.

        Source is marked "sample" so it is clearly not real ingested data.
        This provides a baseline until Phase 3 ingestion is implemented.
        """
        periods_created = 0
        statements_created = 0

        # Sample periods: FY2024 (annual) and Q1-Q4 FY2025 (quarterly)
        for company_id in company_ids:
            # Annual period FY2024
            period_data = {
                "company_id": company_id,
                "period": "FY2024",
                "period_type": "annual",
                "fiscal_year": 2024,
                "quarter": None,
                "start_date": datetime(2023, 4, 1),
                "end_date": datetime(2024, 3, 31),
                "publication_date": datetime(2024, 5, 15),
                "is_restated": False,
                "statement_type": "consolidated",
                "source": "sample",
            }
            existing = await financial_repo.list_financial_periods(
                company_id=company_id, limit=100
            )
            if not any(p.period == "FY2024" for p in existing):
                period_data["created_at"] = datetime.now(timezone.utc)
                period_data["updated_at"] = datetime.now(timezone.utc)
                await financial_repo.create_financial_period(period_data)
                periods_created += 1

            # Quarterly periods FY2025
            quarters = [
                ("Q1 FY2025", 1, datetime(2024, 4, 1), datetime(2024, 6, 30)),
                ("Q2 FY2025", 2, datetime(2024, 7, 1), datetime(2024, 9, 30)),
                ("Q3 FY2025", 3, datetime(2024, 10, 1), datetime(2024, 12, 31)),
                ("Q4 FY2025", 4, datetime(2025, 1, 1), datetime(2025, 3, 31)),
            ]
            for label, q, start, end in quarters:
                existing = await financial_repo.list_financial_periods(
                    company_id=company_id, limit=100
                )
                if not any(p.period == label for p in existing):
                    period_data = {
                        "company_id": company_id,
                        "period": label,
                        "period_type": "quarterly",
                        "fiscal_year": 2025,
                        "quarter": q,
                        "start_date": start,
                        "end_date": end,
                        "publication_date": datetime(2025, 4, 30),
                        "is_restated": False,
                        "statement_type": "consolidated",
                        "source": "sample",
                        "created_at": datetime.now(timezone.utc),
                        "updated_at": datetime.now(timezone.utc),
                    }
                    await financial_repo.create_financial_period(period_data)
                    periods_created += 1

            # Statement line items for FY2024 annual period
            fy2024_periods = await financial_repo.list_financial_periods(
                company_id=company_id, limit=100
            )
            fy2024_period = next((p for p in fy2024_periods if p.period == "FY2024"), None)
            if fy2024_period:
                period_id = str(fy2024_period.id)
                line_items = [
                    ("revenue_from_operations", 100000, "INR_CR", "profit_and_loss"),
                    ("operating_profit", 20000, "INR_CR", "profit_and_loss"),
                    ("net_profit", 15000, "INR_CR", "profit_and_loss"),
                    ("total_debt", 50000, "INR_CR", "balance_sheet"),
                    ("shareholders_equity", 200000, "INR_CR", "balance_sheet"),
                    ("operating_cash_flow", 18000, "INR_CR", "cash_flow"),
                    ("capital_expenditure", 12000, "INR_CR", "cash_flow"),
                ]
                for line_item, value, unit, stmt_type in line_items:
                    # Avoid duplicating by checking line_item directly
                    existing = await financial_repo.list_financial_statements(
                        company_id=company_id, period_id=period_id, limit=100
                    )
                    if not any(s.line_item == line_item for s in existing):
                        statement_data = {
                            "company_id": company_id,
                            "period_id": period_id,
                            "line_item": line_item,
                            "value": float(value),
                            "unit": unit,
                            "statement_type": stmt_type,
                            "source": "sample",
                            "publication_date": datetime(2024, 5, 15),
                            "created_at": datetime.now(timezone.utc),
                            "updated_at": datetime.now(timezone.utc),
                        }
                        await financial_repo.create_financial_statement(statement_data)
                        statements_created += 1

        return {"periods": periods_created, "statements": statements_created}
