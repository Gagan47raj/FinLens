"""Financial calculation domain package.

Deterministic financial calculation engine. The LLM is never used for
arithmetic — all calculations are implemented and tested independently.
"""

from app.domain.financial.calculator import FinancialCalculator
from app.domain.financial.results import CalculationError, CalculationResult

__all__ = [
    "FinancialCalculator",
    "CalculationResult",
    "CalculationError",
]
