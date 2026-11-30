"""Company endpoints."""

from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException, Query, status

from app.repositories.company import count_companies
from app.schemas.company import CompanyCreate, CompanyUpdate
from app.services.company import CompanyService

router = APIRouter()

INITIAL_COMPANIES: List[Dict[str, Any]] = [
    {
        "company_id": "REL001",
        "name": "Reliance Industries Limited",
        "ticker": "RELIANCE",
        "exchange": "NSE",
        "sector": "Energy",
        "industry": "Oil & Gas",
        "isin": "INE002A01018",
        "bse_code": "500325",
        "nse_symbol": "RELIANCE",
        "description": "India's largest private sector conglomerate with interests in energy, petrochemicals, textiles, natural resources, retail, and telecommunications.",
        "business_overview": "Integrated energy and materials company with operations spanning oil and gas exploration, refining, petrochemicals, retail, and digital services (Jio).",
        "key_products_services": "Petrochemicals, petroleum products, retail, digital services, textiles",
        "website": "https://www.ril.com",
        "is_active": True,
    },
    {
        "company_id": "TCS001",
        "name": "Tata Consultancy Services Limited",
        "ticker": "TCS",
        "exchange": "NSE",
        "sector": "Information Technology",
        "industry": "IT Services & Consulting",
        "isin": "INE467B01029",
        "bse_code": "532540",
        "nse_symbol": "TCS",
        "description": "Global IT services, consulting, and business solutions organization, part of the Tata Group.",
        "business_overview": "Provider of IT services, digital and business solutions, with a large global delivery model.",
        "key_products_services": "IT services, consulting, business process services, engineering services",
        "website": "https://www.tcs.com",
        "is_active": True,
    },
    {
        "company_id": "INFY001",
        "name": "Infosys Limited",
        "ticker": "INFY",
        "exchange": "NSE",
        "sector": "Information Technology",
        "industry": "IT Services & Consulting",
        "isin": "INE009A01021",
        "bse_code": "500209",
        "nse_symbol": "INFY",
        "description": "Global leader in next-generation digital services and consulting, headquartered in Bengaluru.",
        "business_overview": "Digital services and consulting firm helping clients with cloud, AI, data, and application modernization.",
        "key_products_services": "Digital services, consulting, Infosys Topaz (AI), Infosys Cobalt (cloud)",
        "website": "https://www.infosys.com",
        "is_active": True,
    },
    {
        "company_id": "HDFC001",
        "name": "HDFC Bank Limited",
        "ticker": "HDFCBANK",
        "exchange": "NSE",
        "sector": "Financials",
        "industry": "Banking",
        "isin": "INE040A01034",
        "bse_code": "500116",
        "nse_symbol": "HDFCBANK",
        "description": "One of India's largest private sector banks, offering banking and financial services.",
        "business_overview": "Retail and wholesale banking, treasury, and other banking services.",
        "key_products_services": "Retail banking, wholesale banking, treasury, loans, deposits",
        "website": "https://www.hdfcbank.com",
        "is_active": True,
    },
    {
        "company_id": "ICICI001",
        "name": "ICICI Bank Limited",
        "ticker": "ICICIBANK",
        "exchange": "NSE",
        "sector": "Financials",
        "industry": "Banking",
        "isin": "INE090A01021",
        "bse_code": "532174",
        "nse_symbol": "ICICIBANK",
        "description": "Multinational banking and financial services company headquartered in Mumbai.",
        "business_overview": "Retail banking, corporate banking, treasury, and insurance services.",
        "key_products_services": "Retail banking, corporate banking, loans, deposits, insurance",
        "website": "https://www.icicibank.com",
        "is_active": True,
    },
    {
        "company_id": "LT001",
        "name": "Larsen & Toubro Limited",
        "ticker": "LT",
        "exchange": "NSE",
        "sector": "Industrials",
        "industry": "Engineering & Construction",
        "isin": "INE018A01030",
        "bse_code": "500510",
        "nse_symbol": "LT",
        "description": "Indian multinational engaged in engineering, procurement, construction, manufacturing, and services.",
        "business_overview": "Technology, engineering, construction, and manufacturing conglomerate with infrastructure and defense interests.",
        "key_products_services": "EPC projects, heavy engineering, defense, IT services, financial services",
        "website": "https://www.larsentoubro.com",
        "is_active": True,
    },
    {
        "company_id": "ITC001",
        "name": "ITC Limited",
        "ticker": "ITC",
        "exchange": "NSE",
        "sector": "Consumer Staples",
        "industry": "Tobacco & FMCG",
        "isin": "INE154A01025",
        "bse_code": "500875",
        "nse_symbol": "ITC",
        "description": "Indian conglomerate with businesses in FMCG, hotels, paperboards, packaging, and agri-business.",
        "business_overview": "Diversified conglomerate with FMCG (cigarettes, foods, personal care), hotels, paperboards, and agriculture.",
        "key_products_services": "Cigarettes, FMCG foods, personal care, hotels, paperboards, packaging",
        "website": "https://www.itcportal.com",
        "is_active": True,
    },
    {
        "company_id": "SUN001",
        "name": "Sun Pharmaceutical Industries Limited",
        "ticker": "SUNPHARMA",
        "exchange": "NSE",
        "sector": "Health Care",
        "industry": "Pharmaceuticals",
        "isin": "INE044A01036",
        "bse_code": "532471",
        "nse_symbol": "SUNPHARMA",
        "description": "Indian multinational pharmaceutical company headquartered in Mumbai.",
        "business_overview": "Specialty generics and branded generics pharmaceutical company with global presence.",
        "key_products_services": "Specialty generics, branded generics, APIs, OTC products",
        "website": "https://www.sunpharma.com",
        "is_active": True,
    },
    {
        "company_id": "BHARTI001",
        "name": "Bharti Airtel Limited",
        "ticker": "BHARTIARTL",
        "exchange": "NSE",
        "sector": "Communication Services",
        "industry": "Telecom Services",
        "isin": "INE397D01024",
        "bse_code": "532454",
        "nse_symbol": "BHARTIARTL",
        "description": "Leading global telecommunications company operating in 18 countries across Asia and Africa.",
        "business_overview": "Mobile services, broadband, digital TV, and enterprise telecom services.",
        "key_products_services": "Mobile voice & data, broadband, enterprise services, digital TV",
        "website": "https://www.airtel.in",
        "is_active": True,
    },
    {
        "company_id": "ASIAN001",
        "name": "Asian Paints Limited",
        "ticker": "ASIANPAINT",
        "exchange": "NSE",
        "sector": "Materials",
        "industry": "Paints & Coatings",
        "isin": "INE021A01026",
        "bse_code": "500820",
        "nse_symbol": "ASIANPAINT",
        "description": "India's largest paint company and one of the world's largest decorative coatings companies.",
        "business_overview": "Manufactures and sells decorative and industrial paints, coatings, and related products.",
        "key_products_services": "Decorative paints, industrial coatings, home decor products",
        "website": "https://www.asianpaints.com",
        "is_active": True,
    },
]


@router.post(
    "/companies/seed",
    response_model=List[Dict[str, Any]],
    status_code=status.HTTP_201_CREATED,
    tags=["companies"],
)
async def seed_companies() -> List[Dict[str, Any]]:
    """Seed the initial ten-company master into the database.

    Idempotent: existing tickers are skipped. This is a development helper
    and would be replaced by a production ingestion pipeline in later phases.
    """
    inserted = await CompanyService.seed_initial_companies(INITIAL_COMPANIES)
    return inserted


@router.get(
    "/companies",
    tags=["companies"],
)
async def list_companies(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Maximum records to return"),
    is_active: bool = Query(True, description="Filter by active status"),
) -> Dict[str, Any]:
    """List companies with pagination."""
    items = await CompanyService.list_companies_service(
        skip=skip, limit=limit, is_active=is_active
    )
    total = await count_companies(is_active=is_active)
    pages = (total + limit - 1) // limit if total else 0
    return {
        "items": items,
        "total": total,
        "page": skip // limit + 1 if limit else 1,
        "page_size": limit,
        "pages": pages,
    }


@router.get(
    "/companies/{ticker}",
    tags=["companies"],
)
async def get_company(ticker: str) -> Dict[str, Any]:
    """Get a company by its ticker symbol."""
    company = await CompanyService.get_company_service(ticker)
    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company with ticker '{ticker}' not found",
        )
    return company


@router.post(
    "/companies",
    response_model=Dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    tags=["companies"],
)
async def create_company(data: Dict[str, Any]) -> Dict[str, Any]:
    """Create a new company."""
    try:
        validated = CompanyCreate(**data)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    try:
        return await CompanyService.create_company_service(validated)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


@router.put(
    "/companies/{company_id}",
    tags=["companies"],
)
async def update_company(company_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing company by internal company_id."""
    from app.schemas.company import CompanyUpdate

    try:
        update_data = CompanyUpdate(**data)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    company = await CompanyService.update_company_service(company_id, update_data)
    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company with id '{company_id}' not found",
        )
    return company


@router.delete(
    "/companies/{company_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["companies"],
)
async def delete_company(company_id: str) -> None:
    """Soft-delete a company by setting is_active to False."""
    deleted = await CompanyService.delete_company_service(company_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company with id '{company_id}' not found",
        )
