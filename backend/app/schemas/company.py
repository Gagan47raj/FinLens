"""API request/response schemas for companies.

Schemas define the API contracts and validation rules. They are distinct from
database models to decouple the API layer from the storage layer.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class CompanyBase(BaseModel):
    company_id: str = Field(..., min_length=1, max_length=32)
    name: str = Field(..., min_length=1, max_length=255)
    ticker: str = Field(..., min_length=1, max_length=32)
    exchange: str = Field(default="NSE", max_length=16)
    sector: Optional[str] = Field(default=None, max_length=128)
    industry: Optional[str] = Field(default=None, max_length=128)
    isin: Optional[str] = Field(default=None, max_length=16)
    bse_code: Optional[str] = Field(default=None, max_length=32)
    nse_symbol: Optional[str] = Field(default=None, max_length=32)
    description: Optional[str] = None
    business_overview: Optional[str] = None
    key_products_services: Optional[str] = None
    website: Optional[str] = None
    is_active: bool = True


class CompanyCreate(CompanyBase):
    pass


class CompanyUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    ticker: Optional[str] = Field(default=None, min_length=1, max_length=32)
    exchange: Optional[str] = Field(default=None, max_length=16)
    sector: Optional[str] = Field(default=None, max_length=128)
    industry: Optional[str] = Field(default=None, max_length=128)
    isin: Optional[str] = Field(default=None, max_length=16)
    bse_code: Optional[str] = Field(default=None, max_length=32)
    nse_symbol: Optional[str] = Field(default=None, max_length=32)
    description: Optional[str] = None
    business_overview: Optional[str] = None
    key_products_services: Optional[str] = None
    website: Optional[str] = None
    is_active: Optional[bool] = None


class CompanyResponse(CompanyBase):
    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CompanyListResponse(BaseModel):
    items: List[CompanyResponse]
    total: int
    page: int
    page_size: int
    pages: int


class HealthResponse(BaseModel):
    status: str
    version: str
    environment: str
    database: str
    services: Dict[str, Any]
