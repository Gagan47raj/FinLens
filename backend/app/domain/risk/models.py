"""Financial risk domain models.

Represents financial risk signals (red flags) and screening rules.
All risk detection is deterministic and rule-based — never LLM-based.
Risk signals are potential indicators, not fraud determinations
(Master Prompt §H, §J).
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class RiskSignalSeverity:
    """Risk signal severity levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class RiskSignalStatus:
    """Risk signal status values."""

    ACTIVE = "active"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"
    UNDER_REVIEW = "under_review"


@dataclass
class RiskSignal:
    """A financial risk signal (red flag) detection.

    Each signal contains deterministic detection data — company, metric,
    rule, threshold, supporting data, source, and confidence.
    """

    id: Optional[str] = None
    company_id: Optional[str] = None
    ticker: Optional[str] = None
    signal_name: str = ""
    severity: str = RiskSignalSeverity.MEDIUM
    detection_date: Optional[datetime] = None
    rule: str = ""
    rule_type: str = ""  # e.g. "receivables_vs_revenue", "debt_to_equity", etc.
    supporting_data: Dict[str, Any] = field(default_factory=dict)
    source: str = ""
    source_document_id: Optional[str] = None
    confidence: float = 0.5  # 0-1, evidence completeness
    confidence_explanation: Optional[str] = None
    status: str = RiskSignalStatus.ACTIVE
    historical_status: Optional[str] = None  # previous status for tracking
    explanation: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "company_id": self.company_id,
            "ticker": self.ticker,
            "signal_name": self.signal_name,
            "severity": self.severity,
            "detection_date": self.detection_date.isoformat()
            if self.detection_date
            else None,
            "rule": self.rule,
            "rule_type": self.rule_type,
            "supporting_data": self.supporting_data,
            "source": self.source,
            "source_document_id": self.source_document_id,
            "confidence": self.confidence,
            "confidence_explanation": self.confidence_explanation,
            "status": self.status,
            "historical_status": self.historical_status,
            "explanation": self.explanation,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat()
            if self.created_at
            else None,
            "updated_at": self.updated_at.isoformat()
            if self.updated_at
            else None,
        }


@dataclass
class ScreeningRuleType:
    """Screening rule type constants."""

    COMPARISON = "comparison"  # e.g. ROCE > 20
    TREND = "trend"  # e.g. revenue growth > 15% for 3 years
    CROSS_METRIC = "cross_metric"  # e.g. debt < cash
    SECTOR = "sector"  # e.g. sector == "Banking"
    COMPOUND = "compound"  # AND/OR combination


@dataclass
class ScreeningOperator:
    """Screening rule operator constants."""

    GT = "gt"  # greater than
    LT = "lt"  # less than
    GTE = "gte"  # greater than or equal
    LTE = "lte"  # less than or equal
    EQ = "eq"  # equal
    NE = "ne"  # not equal
    CONTAINS = "contains"  # string contains
    IN = "in"  # value in list
    NOT_IN = "not_in"  # value not in list
    TREND_UP = "trend_up"  # increasing over N periods
    TREND_DOWN = "trend_down"  # decreasing over N periods


@dataclass
class ScreeningRule:
    """A screening rule definition.

    Represents a single condition in a stock screener DSL.
    All rules are validated before execution — no arbitrary queries.
    """

    id: Optional[str] = None
    rule_type: str = ScreeningRuleType.COMPARISON
    operator: str = ScreeningOperator.GT
    metric_name: str = ""  # e.g. "roce", "debt_to_equity", "revenue_growth_yoy"
    threshold_value: Optional[float] = None
    threshold_unit: Optional[str] = None  # e.g. "PERCENT", "RATIO", "INR_CR"
    period: Optional[str] = None  # e.g. "FY2024", "latest"
    periods_back: Optional[int] = None  # for trend rules (e.g. last 3 periods)
    sector: Optional[str] = None  # for sector rules
    industry: Optional[str] = None  # for industry rules
    tickers: Optional[List[str]] = None  # for explicit ticker lists
    sub_rules: Optional[List["ScreeningRule"]] = None  # for compound rules
    compound_operator: Optional[str] = None  # "AND" or "OR"
    is_negated: bool = False  # NOT the condition
    description: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "rule_type": self.rule_type,
            "operator": self.operator,
            "metric_name": self.metric_name,
            "threshold_value": self.threshold_value,
            "threshold_unit": self.threshold_unit,
            "period": self.period,
            "periods_back": self.periods_back,
            "sector": self.sector,
            "industry": self.industry,
            "tickers": self.tickers,
            "sub_rules": [r.to_dict() for r in (self.sub_rules or [])],
            "compound_operator": self.compound_operator,
            "is_negated": self.is_negated,
            "description": self.description,
            "created_at": self.created_at.isoformat()
            if self.created_at
            else None,
            "updated_at": self.updated_at.isoformat()
            if self.updated_at
            else None,
        }


@dataclass
class ScreeningSpecification:
    """A complete screening specification composed of rules.

    Represents a user's screening request translated into a validated DSL.
    All rules are validated before execution.
    """

    id: Optional[str] = None
    name: Optional[str] = None
    description: Optional[str] = None
    rules: List[ScreeningRule] = field(default_factory=list)
    compound_operator: str = "AND"  # how to combine top-level rules
    limit: int = 50  # max results
    offset: int = 0  # pagination
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "rules": [r.to_dict() for r in self.rules],
            "compound_operator": self.compound_operator,
            "limit": self.limit,
            "offset": self.offset,
            "created_at": self.created_at.isoformat()
            if self.created_at
            else None,
            "updated_at": self.updated_at.isoformat()
            if self.updated_at
            else None,
        }


@dataclass
class ScreeningResult:
    """A screening result for a single company."""

    company_id: str
    ticker: str
    company_name: str
    sector: Optional[str] = None
    industry: Optional[str] = None
    matched_rules: List[str] = field(default_factory=list)
    rule_details: Dict[str, Any] = field(default_factory=dict)
    metric_values: Dict[str, Any] = field(default_factory=dict)
    match_score: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "company_id": self.company_id,
            "ticker": self.ticker,
            "company_name": self.company_name,
            "sector": self.sector,
            "industry": self.industry,
            "matched_rules": self.matched_rules,
            "rule_details": self.rule_details,
            "metric_values": self.metric_values,
            "match_score": self.match_score,
        }
