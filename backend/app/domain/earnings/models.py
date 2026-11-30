"""Earnings intelligence domain models.

Represents earnings calls, management guidance statements, and guidance
outcomes. All data is factual and source-attributed — never fabricated
(Master Prompt §10, §F, §G).
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class EarningsCallType:
    """Earnings call type constants."""

    QUARTERLY = "quarterly"
    ANNUAL = "annual"
    SPECIAL = "special"


@dataclass
class EarningsCall:
    """Earnings call metadata model."""

    id: Optional[str] = None
    company_id: Optional[str] = None
    ticker: Optional[str] = None
    call_type: str = EarningsCallType.QUARTERLY
    fiscal_year: Optional[int] = None
    quarter: Optional[int] = None
    call_date: Optional[datetime] = None
    transcript_url: Optional[str] = None
    transcript_text: Optional[str] = None
    transcript_source: Optional[str] = None
    is_processed: bool = False
    processing_status: str = "pending"  # pending, processing, completed, failed
    processing_error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "company_id": self.company_id,
            "ticker": self.ticker,
            "call_type": self.call_type,
            "fiscal_year": self.fiscal_year,
            "quarter": self.quarter,
            "call_date": self.call_date.isoformat() if self.call_date else None,
            "transcript_url": self.transcript_url,
            "transcript_source": self.transcript_source,
            "is_processed": self.is_processed,
            "processing_status": self.processing_status,
            "processing_error": self.processing_error,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


@dataclass
class GuidanceStatus:
    """Guidance achievement status constants."""

    ACHIEVED = "achieved"
    MISSED = "missed"
    PARTIALLY_ACHIEVED = "partially_achieved"
    PENDING = "pending"
    WITHDRAWN = "withdrawn"
    UNVERIFIABLE = "unverifiable"


@dataclass
class ManagementGuidance:
    """Management guidance statement model.

    Represents a statement made by management during an earnings call or
    other disclosure. Includes the original statement, expected value,
    target period, and conditions.
    """

    id: Optional[str] = None
    earnings_call_id: Optional[str] = None
    company_id: Optional[str] = None
    ticker: Optional[str] = None
    guidance_category: str = ""  # revenue, margin, growth, capex, etc.
    statement_text: str = ""
    statement_date: Optional[datetime] = None
    expected_value: Optional[float] = None
    expected_value_unit: Optional[str] = None
    target_period: Optional[str] = None  # e.g. "FY2025", "Q1 FY2026"
    conditions: Optional[str] = None  # conditions under which guidance applies
    is_explicit_numerical: bool = False  # explicit numerical vs qualitative
    is_conditional: bool = False  # conditional statement
    is_aspirational: bool = False  # aspirational statement
    source_document: Optional[str] = None
    source_page: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "earnings_call_id": self.earnings_call_id,
            "company_id": self.company_id,
            "ticker": self.ticker,
            "guidance_category": self.guidance_category,
            "statement_text": self.statement_text,
            "statement_date": self.statement_date.isoformat() if self.statement_date else None,
            "expected_value": self.expected_value,
            "expected_value_unit": self.expected_value_unit,
            "target_period": self.target_period,
            "conditions": self.conditions,
            "is_explicit_numerical": self.is_explicit_numerical,
            "is_conditional": self.is_conditional,
            "is_aspirational": self.is_aspirational,
            "source_document": self.source_document,
            "source_page": self.source_page,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


@dataclass
class GuidanceOutcome:
    """Guidance outcome model.

    Tracks the actual outcome vs the management guidance. Does NOT
    automatically label management as dishonest when guidance is missed
    (Master Prompt §G).
    """

    id: Optional[str] = None
    guidance_id: Optional[str] = None
    company_id: Optional[str] = None
    ticker: Optional[str] = None
    actual_value: Optional[float] = None
    actual_value_unit: Optional[str] = None
    actual_period: Optional[str] = None
    outcome_date: Optional[datetime] = None
    achievement_status: str = GuidanceStatus.PENDING
    achievement_explanation: Optional[str] = None
    context_notes: Optional[str] = None  # context for missed/achieved guidance
    data_source: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "guidance_id": self.guidance_id,
            "company_id": self.company_id,
            "ticker": self.ticker,
            "actual_value": self.actual_value,
            "actual_value_unit": self.actual_value_unit,
            "actual_period": self.actual_period,
            "outcome_date": self.outcome_date.isoformat() if self.outcome_date else None,
            "achievement_status": self.achievement_status,
            "achievement_explanation": self.achievement_explanation,
            "context_notes": self.context_notes,
            "data_source": self.data_source,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
