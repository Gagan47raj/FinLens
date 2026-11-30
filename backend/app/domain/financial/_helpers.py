"""Helper functions for deterministic financial calculations.

All functions are pure and side-effect free. They handle missing data,
zero denominators, negative values, and different units consistently.
"""

from typing import Any, Dict, List, Optional

# Validation status constants
VERIFIED = "verified"
PENDING = "pending"
FAILED = "failed"
INSUFFICIENT_DATA = "insufficient_data"


def safe_divide(numerator: Optional[float], denominator: Optional[float]) -> Optional[float]:
    """Safely divide two numbers. Returns None if either is None or denominator is zero."""
    if numerator is None or denominator is None:
        return None
    try:
        num = float(numerator)
        den = float(denominator)
    except (TypeError, ValueError):
        return None
    if den == 0:
        return None
    return num / den


def safe_subtract(a: Optional[float], b: Optional[float]) -> Optional[float]:
    """Safely subtract b from a. Returns None if either is None."""
    if a is None or b is None:
        return None
    try:
        return float(a) - float(b)
    except (TypeError, ValueError):
        return None


def safe_multiply(a: Optional[float], b: Optional[float]) -> Optional[float]:
    """Safely multiply two numbers. Returns None if either is None."""
    if a is None or b is None:
        return None
    try:
        return float(a) * float(b)
    except (TypeError, ValueError):
        return None


def growth_rate(current: Optional[float], previous: Optional[float]) -> Optional[float]:
    """Calculate growth rate: (current - previous) / previous * 100.

    Returns None if data is missing or previous is zero (avoid division by zero).
    """
    if current is None or previous is None:
        return None
    try:
        cur = float(current)
        prev = float(previous)
    except (TypeError, ValueError):
        return None
    if prev == 0:
        return None
    return ((cur - prev) / prev) * 100


def cagr(beginning_value: Optional[float], ending_value: Optional[float], num_periods: int) -> Optional[float]:
    """Calculate Compound Annual Growth Rate: (ending/beginning)^(1/n) - 1 * 100.

    Returns None if data is missing, beginning is zero or negative, or periods <= 0.
    """
    if beginning_value is None or ending_value is None:
        return None
    if num_periods <= 0:
        return None
    try:
        beg = float(beginning_value)
        end = float(ending_value)
    except (TypeError, ValueError):
        return None
    if beg <= 0:
        return None
    try:
        return ((end / beg) ** (1.0 / num_periods) - 1) * 100
    except (OverflowError, ZeroDivisionError):
        return None


def build_result(
    metric_name: str,
    formula: str,
    input_values: Dict[str, Any],
    reporting_periods: List[str],
    unit: str,
    value: Optional[float],
    validation_status: str = VERIFIED,
    source_references: Optional[List[str]] = None,
    statement_type: Optional[str] = None,
    consolidated_or_standalone: Optional[str] = None,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """Build a standardized calculation result dict."""
    from app.domain.financial.results import CalculationResult

    result = CalculationResult(
        metric_name=metric_name,
        formula=formula,
        input_values=input_values,
        reporting_periods=reporting_periods,
        unit=unit,
        value=value,
        validation_status=validation_status,
        source_references=source_references or [],
        statement_type=statement_type,
        consolidated_or_standalone=consolidated_or_standalone,
    )
    return result.to_dict()
