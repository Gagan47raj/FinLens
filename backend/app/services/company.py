"""Company business service.

Coordinates repository calls and applies business rules. Keeps business logic
out of API endpoints.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.repositories import company as company_repo
from app.schemas.company import CompanyCreate, CompanyUpdate


class CompanyService:
    """Service for company operations."""

    @staticmethod
    async def seed_initial_companies(companies: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Seed the initial company master if companies do not already exist.

        Returns a list of companies that were inserted (skips existing ones).
        """
        inserted: List[Dict[str, Any]] = []
        for data in companies:
            existing = await company_repo.get_company_by_ticker(data["ticker"])
            if existing:
                continue
            company_data = {
                **data,
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc),
            }
            created = await company_repo.create_company(company_data)
            inserted.append(
                {
                    "id": created.id,
                    "company_id": created.company_id,
                    "name": created.name,
                    "ticker": created.ticker,
                }
            )
        return inserted

    @staticmethod
    async def list_companies_service(
        skip: int = 0,
        limit: int = 50,
        is_active: Optional[bool] = None,
    ) -> List[Dict[str, Any]]:
        companies = await company_repo.list_companies(skip=skip, limit=limit, is_active=is_active)
        return [
            {
                "id": c.id,
                "company_id": c.company_id,
                "name": c.name,
                "ticker": c.ticker,
                "exchange": c.exchange,
                "sector": c.sector,
                "industry": c.industry,
                "isin": c.isin,
                "bse_code": c.bse_code,
                "nse_symbol": c.nse_symbol,
                "description": c.description,
                "business_overview": c.business_overview,
                "key_products_services": c.key_products_services,
                "website": c.website,
                "is_active": c.is_active,
                "created_at": c.created_at.isoformat(),
                "updated_at": c.updated_at.isoformat(),
            }
            for c in companies
        ]

    @staticmethod
    async def get_company_service(ticker: str) -> Optional[Dict[str, Any]]:
        company = await company_repo.get_company_by_ticker(ticker)
        if company is None:
            return None
        return {
            "id": company.id,
            "company_id": company.company_id,
            "name": company.name,
            "ticker": company.ticker,
            "exchange": company.exchange,
            "sector": company.sector,
            "industry": company.industry,
            "isin": company.isin,
            "bse_code": company.bse_code,
            "nse_symbol": company.nse_symbol,
            "description": company.description,
            "business_overview": company.business_overview,
            "key_products_services": company.key_products_services,
            "website": company.website,
            "is_active": company.is_active,
            "created_at": company.created_at.isoformat(),
            "updated_at": company.updated_at.isoformat(),
        }

    @staticmethod
    async def create_company_service(data: CompanyCreate) -> Dict[str, Any]:
        existing = await company_repo.get_company_by_ticker(data.ticker)
        if existing:
            raise ValueError(f"Company with ticker {data.ticker} already exists")
        company_data = {
            **data.model_dump(),
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }
        created = await company_repo.create_company(company_data)
        return {
            "id": created.id,
            "company_id": created.company_id,
            "name": created.name,
            "ticker": created.ticker,
        }

    @staticmethod
    async def update_company_service(
        company_id: str,
        update_data: CompanyUpdate,
    ) -> Optional[Dict[str, Any]]:
        company = await company_repo.update_company(company_id, update_data)
        if company is None:
            return None
        return {
            "id": company.id,
            "company_id": company.company_id,
            "name": company.name,
            "ticker": company.ticker,
            "exchange": company.exchange,
            "sector": company.sector,
            "industry": company.industry,
            "isin": company.isin,
            "bse_code": company.bse_code,
            "nse_symbol": company.nse_symbol,
            "description": company.description,
            "business_overview": company.business_overview,
            "key_products_services": company.key_products_services,
            "website": company.website,
            "is_active": company.is_active,
            "created_at": company.created_at.isoformat(),
            "updated_at": company.updated_at.isoformat(),
        }

    @staticmethod
    async def delete_company_service(company_id: str) -> bool:
        return await company_repo.delete_company(company_id)
