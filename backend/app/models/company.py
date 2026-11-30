"""Company master data model.

Represents a company in the FinLens AI universe. A company is distinct from a
security: one company may have multiple securities (e.g. different share
classes or listings on NSE and BSE). This separation ensures a ticker alone is
never assumed to uniquely identify a security across all data sources.
"""

from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class CompanyBase(BaseModel):
    """Shared company fields."""

    company_id: str = Field(
        ...,
        description="Internal unique company identifier (e.g. REL001)",
        min_length=1,
        max_length=32,
    )
    name: str = Field(..., description="Company legal name", min_length=1, max_length=255)
    ticker: str = Field(..., description="Primary ticker symbol", min_length=1, max_length=32)
    exchange: str = Field(
        default="NSE",
        description="Primary exchange (NSE/BSE)",
        max_length=16,
    )
    sector: Optional[str] = Field(default=None, description="GICS sector", max_length=128)
    industry: Optional[str] = Field(default=None, description="GICS industry", max_length=128)
    isin: Optional[str] = Field(default=None, description="ISIN code", max_length=16)
    bse_code: Optional[str] = Field(default=None, description="BSE security code", max_length=32)
    nse_symbol: Optional[str] = Field(default=None, description="NSE symbol", max_length=32)
    description: Optional[str] = Field(default=None, description="Company description")
    business_overview: Optional[str] = Field(default=None, description="Business overview")
    key_products_services: Optional[str] = Field(
        default=None,
        description="Key products and services",
    )
    website: Optional[str] = Field(default=None, description="Company website URL")
    is_active: bool = Field(default=True, description="Whether the company is active")


class CompanyCreate(CompanyBase):
    """Fields required to create a company."""


class CompanyUpdate(BaseModel):
    """Fields updatable on a company (all optional)."""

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


class CompanyInDB(CompanyBase):
    """Company as stored in the database."""

    id: str = Field(..., description="MongoDB document _id as string")
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CompanyResponse(CompanyBase):
    """Company returned to API clients."""

    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Mapping from internal company_id to source-specific security identifiers.
# This is the security mapping layer: a ticker is not a unique key across sources.
class SecurityMappingBase(BaseModel):
    company_id: str
    source: str = Field(..., description="Data source name (e.g. NSE, BSE, screener)")
    source_security_id: str = Field(
        ...,
        description="Security identifier within the source",
    )
    source_ticker: Optional[str] = None


class SecurityMapping(SecurityMappingBase):
    id: str
    created_at: datetime

    class Config:
        from_attributes = True
