"""Calculation result models.

Every financial calculation result includes:
- Formula
- Input values
- Reporting periods
- Units
- Calculation result
- Source references
- Validation status

The LLM is never used for arithmetic — all calculations are deterministic.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


@dataclass
class CalculationResult:
    """Result of a deterministic financial calculation."""

    metric_name: str
    formula: str
    input_values: Dict[str, Any]
    reporting_periods: List[str]
    unit: str
    value: Optional[float]
    validation_status: str  # "verified", "pending", "failed", "insufficient_data"
    source_references: List[str] = field(default_factory=list)
    statement_type: Optional[str] = None  # "profit_and_loss", "balance_sheet", "cash_flow"
    consolidated_or_standalone: Optional[str] = None
    calculation_date: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    notes: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "metric_name": self.metric_name,
            "formula": self.formula,
            "input_values": self.input_values,
            "reporting_periods": self.reporting_periods,
            "unit": self.unit,
            "value": self.value,
            "validation_status": self.validation_status,
            "source_references": self.source_references,
            "statement_type": self.statement_type,
            "consolidated_or_standalone": self.consolidated_or_standalone,
            "calculation_date": self.calculation_date.isoformat(),
            "notes": self.notes,
        }


@dataclass
class CalculationError:
    """Error details for a failed calculation."""

    metric_name: str
    error_type: str  # "missing_data", "zero_denominator", "invalid_input", "insufficient_periods"
    message: str
    input_values: Dict[str, Any] = field(default_factory=dict)
    reporting_periods: List[str] = field(default_factory=list)
