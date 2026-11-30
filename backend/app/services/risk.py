"""Financial risk scanner service.

Implements deterministic financial red flag detection rules. All signals are
rule-based — never LLM-based. Risk signals are potential indicators, NOT
fraud determinations (Master Prompt §H).

Also implements the screening DSL validation and execution (Master Prompt §J).
"""

import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from app.domain.risk.models import (
    RiskSignal,
    RiskSignalSeverity,
    RiskSignalStatus,
    ScreeningOperator,
    ScreeningRule,
    ScreeningRuleType,
    ScreeningSpecification,
    ScreeningResult,
)
from app.repositories import risk as risk_repo

logger = logging.getLogger("finlens.services.risk")


class RiskService:
    """Service for financial risk detection and screening."""

    # ------------------------------------------------------------------
    # Risk Signal Detection
    # ------------------------------------------------------------------

    @staticmethod
    async def detect_risk_signals(
        company_id: str,
        ticker: str,
        financial_data: Dict[str, Any],
        sector: Optional[str] = None,
        source: str = "risk_engine",
        source_document_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Run all applicable risk detection rules for a company.

        Args:
            company_id: Internal company ID.
            ticker: Company ticker.
            financial_data: Dict of financial metrics keyed by metric name.
            sector: Company sector (for sector-specific rules).
            source: Data source name.
            source_document_id: Source document ID for attribution.

        Returns:
            List of detected risk signal dicts.
        """
        signals: List[Dict[str, Any]] = []

        # Receivables growing faster than revenue
        signal = RiskService._check_receivables_vs_revenue(
            company_id, ticker, financial_data, source, source_document_id
        )
        if signal:
            signals.append(signal)

        # Declining operating cash flow
        signal = RiskService._check_operating_cash_flow(
            company_id, ticker, financial_data, source, source_document_id
        )
        if signal:
            signals.append(signal)

        # Poor cash conversion
        signal = RiskService._check_cash_conversion(
            company_id, ticker, financial_data, source, source_document_id
        )
        if signal:
            signals.append(signal)

        # Debt increasing significantly
        signal = RiskService._check_debt_increase(
            company_id, ticker, financial_data, source, source_document_id
        )
        if signal:
            signals.append(signal)

        # Deteriorating interest coverage
        signal = RiskService._check_interest_coverage(
            company_id, ticker, financial_data, source, source_document_id
        )
        if signal:
            signals.append(signal)

        # Margin compression
        signal = RiskService._check_margin_compression(
            company_id, ticker, financial_data, source, source_document_id
        )
        if signal:
            signals.append(signal)

        # Inventory accumulation
        signal = RiskService._check_inventory_accumulation(
            company_id, ticker, financial_data, source, source_document_id
        )
        if signal:
            signals.append(signal)

        # Declining profitability
        signal = RiskService._check_profitability_decline(
            company_id, ticker, financial_data, source, source_document_id
        )
        if signal:
            signals.append(signal)

        # Increasing working capital requirements
        signal = RiskService._check_working_capital_increase(
            company_id, ticker, financial_data, source, source_document_id
        )
        if signal:
            signals.append(signal)

        # Store all detected signals
        stored_signals: List[Dict[str, Any]] = []
        for signal_dict in signals:
            try:
                created = await risk_repo.create_risk_signal(signal_dict)
                stored_signals.append({
                    "id": created.id,
                    "company_id": created.company_id,
                    "ticker": created.ticker,
                    "signal_name": created.signal_name,
                    "severity": created.severity,
                    "rule": created.rule,
                    "rule_type": created.rule_type,
                    "value": created.supporting_data.get("value"),
                    "threshold": created.supporting_data.get("threshold"),
                    "unit": created.supporting_data.get("unit"),
                    "confidence": created.confidence,
                    "status": created.status,
                    "detection_date": created.detection_date.isoformat()
                    if created.detection_date
                    else None,
                })
            except Exception as exc:
                logger.error("Failed to store risk signal: %s", exc)

        return stored_signals

    # ------------------------------------------------------------------
    # Individual Risk Rules
    # ------------------------------------------------------------------

    @staticmethod
    def _check_receivables_vs_revenue(
        company_id: str,
        ticker: str,
        data: Dict[str, Any],
        source: str,
        source_document_id: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        """Flag if receivables growing faster than revenue."""
        receivables_growth = data.get("receivables_growth_yoy")
        revenue_growth = data.get("revenue_growth_yoy")

        if receivables_growth is None or revenue_growth is None:
            return None

        try:
            rv = float(receivables_growth)
            rg = float(revenue_growth)
        except (TypeError, ValueError):
            return None

        if rv > rg and rg >= 0:
            return {
                "company_id": company_id,
                "ticker": ticker,
                "signal_name": "Receivables growing faster than revenue",
                "severity": RiskSignalSeverity.MEDIUM,
                "detection_date": datetime.now(timezone.utc),
                "rule": "receivables_growth > revenue_growth",
                "rule_type": "cross_metric",
                "supporting_data": {
                    "receivables_growth": rv,
                    "revenue_growth": rg,
                    "difference": rv - rg,
                    "unit": "PERCENT",
                },
                "source": source,
                "source_document_id": source_document_id,
                "confidence": 0.7,
                "confidence_explanation": "Based on reported YoY growth rates",
                "status": RiskSignalStatus.ACTIVE,
                "explanation": (
                    f"Receivables grew {rv:.1f}% YoY while revenue grew "
                    f"{rg:.1f}% YoY, suggesting potential collection issues."
                ),
            }
        return None

    @staticmethod
    def _check_operating_cash_flow(
        company_id: str,
        ticker: str,
        data: Dict[str, Any],
        source: str,
        source_document_id: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        """Flag if operating cash flow is declining."""
        ocf_change = data.get("operating_cash_flow_growth_yoy")

        if ocf_change is None:
            return None

        try:
            ocf = float(ocf_change)
        except (TypeError, ValueError):
            return None

        if ocf < 0:
            return {
                "company_id": company_id,
                "ticker": ticker,
                "signal_name": "Declining operating cash flow",
                "severity": RiskSignalSeverity.HIGH,
                "detection_date": datetime.now(timezone.utc),
                "rule": "operating_cash_flow_growth < 0",
                "rule_type": "comparison",
                "supporting_data": {
                    "operating_cash_flow_growth": ocf,
                    "unit": "PERCENT",
                },
                "source": source,
                "source_document_id": source_document_id,
                "confidence": 0.8,
                "confidence_explanation": "Based on reported operating cash flow growth",
                "status": RiskSignalStatus.ACTIVE,
                "explanation": (
                    f"Operating cash flow declined {abs(ocf):.1f}% YoY, "
                    f"indicating potential cash generation issues."
                ),
            }
        return None

    @staticmethod
    def _check_cash_conversion(
        company_id: str,
        ticker: str,
        data: Dict[str, Any],
        source: str,
        source_document_id: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        """Flag if cash conversion ratio is poor (< 0.5)."""
        cash_conversion = data.get("cash_conversion")

        if cash_conversion is None:
            return None

        try:
            cc = float(cash_conversion)
        except (TypeError, ValueError):
            return None

        if cc < 0.5:
            return {
                "company_id": company_id,
                "ticker": ticker,
                "signal_name": "Poor cash conversion",
                "severity": RiskSignalSeverity.MEDIUM,
                "detection_date": datetime.now(timezone.utc),
                "rule": "cash_conversion < 0.5",
                "rule_type": "comparison",
                "supporting_data": {
                    "cash_conversion": cc,
                    "threshold": 0.5,
                    "unit": "RATIO",
                },
                "source": source,
                "source_document_id": source_document_id,
                "confidence": 0.7,
                "confidence_explanation": "Based on reported cash conversion ratio",
                "status": RiskSignalStatus.ACTIVE,
                "explanation": (
                    f"Cash conversion ratio of {cc:.2f} is below 0.5 threshold, "
                    f"suggesting poor earnings-to-cash conversion."
                ),
            }
        return None

    @staticmethod
    def _check_debt_increase(
        company_id: str,
        ticker: str,
        data: Dict[str, Any],
        source: str,
        source_document_id: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        """Flag if debt increasing significantly (> 50% YoY)."""
        debt_growth = data.get("debt_growth_yoy")

        if debt_growth is None:
            return None

        try:
            dg = float(debt_growth)
        except (TypeError, ValueError):
            return None

        if dg > 50:
            return {
                "company_id": company_id,
                "ticker": ticker,
                "signal_name": "Debt increasing significantly",
                "severity": RiskSignalSeverity.HIGH,
                "detection_date": datetime.now(timezone.utc),
                "rule": "debt_growth > 50%",
                "rule_type": "comparison",
                "supporting_data": {
                    "debt_growth": dg,
                    "threshold": 50.0,
                    "unit": "PERCENT",
                },
                "source": source,
                "source_document_id": source_document_id,
                "confidence": 0.8,
                "confidence_explanation": "Based on reported debt growth rate",
                "status": RiskSignalStatus.ACTIVE,
                "explanation": (
                    f"Debt grew {dg:.1f}% YoY, significantly above 50% threshold."
                ),
            }
        return None

    @staticmethod
    def _check_interest_coverage(
        company_id: str,
        ticker: str,
        data: Dict[str, Any],
        source: str,
        source_document_id: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        """Flag if interest coverage deteriorating (< 2.0)."""
        interest_coverage = data.get("interest_coverage_ratio")

        if interest_coverage is None:
            return None

        try:
            ic = float(interest_coverage)
        except (TypeError, ValueError):
            return None

        if ic < 2.0:
            return {
                "company_id": company_id,
                "ticker": ticker,
                "signal_name": "Deteriorating interest coverage",
                "severity": RiskSignalSeverity.HIGH,
                "detection_date": datetime.now(timezone.utc),
                "rule": "interest_coverage < 2.0",
                "rule_type": "comparison",
                "supporting_data": {
                    "interest_coverage": ic,
                    "threshold": 2.0,
                    "unit": "RATIO",
                },
                "source": source,
                "source_document_id": source_document_id,
                "confidence": 0.8,
                "confidence_explanation": "Based on reported interest coverage ratio",
                "status": RiskSignalStatus.ACTIVE,
                "explanation": (
                    f"Interest coverage ratio of {ic:.2f} is below 2.0, "
                    f"indicating potential difficulty servicing debt."
                ),
            }
        return None

    @staticmethod
    def _check_margin_compression(
        company_id: str,
        ticker: str,
        data: Dict[str, Any],
        source: str,
        source_document_id: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        """Flag if margins compressing significantly (> 5pp decline)."""
        margin_change = data.get("net_profit_margin_change_yoy")

        if margin_change is None:
            return None

        try:
            mc = float(margin_change)
        except (TypeError, ValueError):
            return None

        if mc < -5:
            return {
                "company_id": company_id,
                "ticker": ticker,
                "signal_name": "Margin compression",
                "severity": RiskSignalSeverity.MEDIUM,
                "detection_date": datetime.now(timezone.utc),
                "rule": "net_profit_margin_change < -5%",
                "rule_type": "comparison",
                "supporting_data": {
                    "margin_change": mc,
                    "threshold": -5.0,
                    "unit": "PERCENT",
                },
                "source": source,
                "source_document_id": source_document_id,
                "confidence": 0.7,
                "confidence_explanation": "Based on reported margin change",
                "status": RiskSignalStatus.ACTIVE,
                "explanation": (
                    f"Net profit margin declined {abs(mc):.1f}% YoY, "
                    f"indicating margin compression."
                ),
            }
        return None

    @staticmethod
    def _check_inventory_accumulation(
        company_id: str,
        ticker: str,
        data: Dict[str, Any],
        source: str,
        source_document_id: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        """Flag if inventory growing faster than revenue."""
        inventory_growth = data.get("inventory_growth_yoy")
        revenue_growth = data.get("revenue_growth_yoy")

        if inventory_growth is None or revenue_growth is None:
            return None

        try:
            ig = float(inventory_growth)
            rg = float(revenue_growth)
        except (TypeError, ValueError):
            return None

        if ig > rg and rg >= 0:
            return {
                "company_id": company_id,
                "ticker": ticker,
                "signal_name": "Inventory accumulation",
                "severity": RiskSignalSeverity.MEDIUM,
                "detection_date": datetime.now(timezone.utc),
                "rule": "inventory_growth > revenue_growth",
                "rule_type": "cross_metric",
                "supporting_data": {
                    "inventory_growth": ig,
                    "revenue_growth": rg,
                    "difference": ig - rg,
                    "unit": "PERCENT",
                },
                "source": source,
                "source_document_id": source_document_id,
                "confidence": 0.6,
                "confidence_explanation": "Based on reported inventory and revenue growth",
                "status": RiskSignalStatus.ACTIVE,
                "explanation": (
                    f"Inventory grew {ig:.1f}% YoY while revenue grew "
                    f"{rg:.1f}% YoY, suggesting potential overstocking."
                ),
            }
        return None

    @staticmethod
    def _check_profitability_decline(
        company_id: str,
        ticker: str,
        data: Dict[str, Any],
        source: str,
        source_document_id: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        """Flag if profitability declining (> 10% decline)."""
        profit_change = data.get("net_profit_growth_yoy")

        if profit_change is None:
            return None

        try:
            pc = float(profit_change)
        except (TypeError, ValueError):
            return None

        if pc < -10:
            return {
                "company_id": company_id,
                "ticker": ticker,
                "signal_name": "Declining profitability",
                "severity": RiskSignalSeverity.MEDIUM,
                "detection_date": datetime.now(timezone.utc),
                "rule": "net_profit_growth < -10%",
                "rule_type": "comparison",
                "supporting_data": {
                    "profit_change": pc,
                    "threshold": -10.0,
                    "unit": "PERCENT",
                },
                "source": source,
                "source_document_id": source_document_id,
                "confidence": 0.7,
                "confidence_explanation": "Based on reported profit growth",
                "status": RiskSignalStatus.ACTIVE,
                "explanation": (
                    f"Net profit declined {abs(pc):.1f}% YoY, "
                    f"indicating deteriorating profitability."
                ),
            }
        return None

    @staticmethod
    def _check_working_capital_increase(
        company_id: str,
        ticker: str,
        data: Dict[str, Any],
        source: str,
        source_document_id: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        """Flag if working capital requirements increasing (> 20% YoY)."""
        wc_change = data.get("working_capital_change_yoy")

        if wc_change is None:
            return None

        try:
            wc = float(wc_change)
        except (TypeError, ValueError):
            return None

        if wc > 20:
            return {
                "company_id": company_id,
                "ticker": ticker,
                "signal_name": "Increasing working capital requirements",
                "severity": RiskSignalSeverity.MEDIUM,
                "detection_date": datetime.now(timezone.utc),
                "rule": "working_capital_change > 20%",
                "rule_type": "comparison",
                "supporting_data": {
                    "working_capital_change": wc,
                    "threshold": 20.0,
                    "unit": "PERCENT",
                },
                "source": source,
                "source_document_id": source_document_id,
                "confidence": 0.6,
                "confidence_explanation": "Based on reported working capital change",
                "status": RiskSignalStatus.ACTIVE,
                "explanation": (
                    f"Working capital requirements increased {wc:.1f}% YoY, "
                    f"indicating potential liquidity pressure."
                ),
            }
        return None

    # ------------------------------------------------------------------
    # Screening DSL Validation and Execution
    # ------------------------------------------------------------------

    @staticmethod
    def validate_screening_spec(spec: ScreeningSpecification) -> List[str]:
        """Validate a screening specification.

        Returns list of validation errors. Empty list means valid.
        All rules are validated before execution — no arbitrary queries.
        """
        errors: List[str] = []

        if not spec.rules:
            errors.append("At least one screening rule is required")
            return errors

        if spec.compound_operator not in ("AND", "OR"):
            errors.append(f"Invalid compound operator: {spec.compound_operator}")
            return errors

        if spec.limit < 1 or spec.limit > 1000:
            errors.append("Limit must be between 1 and 1000")

        if spec.offset < 0:
            errors.append("Offset must be non-negative")

        for i, rule in enumerate(spec.rules):
            rule_errors = RiskService._validate_screening_rule(rule, i)
            errors.extend(rule_errors)

        return errors

    @staticmethod
    def _validate_screening_rule(rule: ScreeningRule, index: int) -> List[str]:
        """Validate a single screening rule."""
        errors: List[str] = []
        prefix = f"Rule [{index}]"

        if not rule.rule_type:
            errors.append(f"{prefix}: rule_type is required")
        elif rule.rule_type not in (
            ScreeningRuleType.COMPARISON,
            ScreeningRuleType.TREND,
            ScreeningRuleType.CROSS_METRIC,
            ScreeningRuleType.SECTOR,
            ScreeningRuleType.COMPOUND,
        ):
            errors.append(f"{prefix}: Invalid rule_type '{rule.rule_type}'")

        if not rule.operator:
            errors.append(f"{prefix}: operator is required")
        elif rule.operator not in (
            ScreeningOperator.GT,
            ScreeningOperator.LT,
            ScreeningOperator.GTE,
            ScreeningOperator.LTE,
            ScreeningOperator.EQ,
            ScreeningOperator.NE,
            ScreeningOperator.CONTAINS,
            ScreeningOperator.IN,
            ScreeningOperator.NOT_IN,
            ScreeningOperator.TREND_UP,
            ScreeningOperator.TREND_DOWN,
        ):
            errors.append(f"{prefix}: Invalid operator '{rule.operator}'")

        # Comparison rules need metric_name and threshold_value
        if rule.rule_type == ScreeningRuleType.COMPARISON:
            if not rule.metric_name:
                errors.append(f"{prefix}: metric_name is required for comparison rules")
            if rule.threshold_value is None:
                errors.append(
                    f"{prefix}: threshold_value is required for comparison rules"
                )

        # Trend rules need metric_name and periods_back
        if rule.rule_type == ScreeningRuleType.TREND:
            if not rule.metric_name:
                errors.append(f"{prefix}: metric_name is required for trend rules")
            if rule.periods_back is None or rule.periods_back < 1:
                errors.append(
                    f"{prefix}: periods_back must be >= 1 for trend rules"
                )

        # Compound rules need sub_rules
        if rule.rule_type == ScreeningRuleType.COMPOUND:
            if not rule.sub_rules or len(rule.sub_rules) < 2:
                errors.append(
                    f"{prefix}: compound rules need at least 2 sub_rules"
                )
            if rule.compound_operator not in ("AND", "OR"):
                errors.append(
                    f"{prefix}: compound_operator must be 'AND' or 'OR'"
                )
            for j, sub in enumerate(rule.sub_rules or []):
                sub_errors = RiskService._validate_screening_rule(sub, j)
                errors.extend([f"{prefix}.sub[{j}]: {e}" for e in sub_errors])

        return errors

    @staticmethod
    def evaluate_screening_rule(
        rule: ScreeningRule,
        company_data: Dict[str, Any],
    ) -> bool:
        """Evaluate a single screening rule against company data.

        Returns True if the company matches the rule.
        """
        try:
            return RiskService._evaluate_rule(rule, company_data)
        except Exception as exc:
            logger.warning("Rule evaluation failed: %s", exc)
            return False

    @staticmethod
    def _evaluate_rule(
        rule: ScreeningRule,
        data: Dict[str, Any],
    ) -> bool:
        """Evaluate a screening rule against company data dictionary."""

        rule_type = rule.rule_type
        operator = rule.operator

        # Compound rules
        if rule_type == ScreeningRuleType.COMPOUND:
            sub_results = [
                RiskService._evaluate_rule(sub, data)
                for sub in (rule.sub_rules or [])
            ]
            if rule.compound_operator == "AND":
                return all(sub_results)
            elif rule.compound_operator == "OR":
                return any(sub_results)
            return False

        # Get the value to compare
        value = None
        if rule.metric_name:
            value = data.get(rule.metric_name)

        # Sector/industry rules
        if rule_type == ScreeningRuleType.SECTOR:
            if rule.operator == ScreeningOperator.EQ:
                return data.get("sector") == rule.sector
            elif rule.operator == ScreeningOperator.NE:
                return data.get("sector") != rule.sector
            return False

        # Ticker list rules
        if rule.operator == ScreeningOperator.IN:
            return data.get("ticker") in (rule.tickers or [])
        if rule.operator == ScreeningOperator.NOT_IN:
            return data.get("ticker") not in (rule.tickers or [])

        # Comparison operators
        if value is None:
            return False

        try:
            val = float(value)
            threshold = float(rule.threshold_value)
        except (TypeError, ValueError):
            # String comparison
            if rule.operator == ScreeningOperator.EQ:
                return str(value) == str(rule.threshold_value)
            elif rule.operator == ScreeningOperator.NE:
                return str(value) != str(rule.threshold_value)
            elif rule.operator == ScreeningOperator.CONTAINS:
                return str(rule.threshold_value).lower() in str(value).lower()
            return False

        # Numeric comparison
        if rule.operator == ScreeningOperator.GT:
            return val > threshold
        elif rule.operator == ScreeningOperator.LT:
            return val < threshold
        elif rule.operator == ScreeningOperator.GTE:
            return val >= threshold
        elif rule.operator == ScreeningOperator.LTE:
            return val <= threshold
        elif rule.operator == ScreeningOperator.EQ:
            return abs(val - threshold) < 0.001
        elif rule.operator == ScreeningOperator.NE:
            return abs(val - threshold) >= 0.001

        return False

    @staticmethod
    async def run_screening(
        spec: ScreeningSpecification,
        companies_data: List[Dict[str, Any]],
    ) -> List[ScreeningResult]:
        """Run a screening specification against company data.

        Returns list of matching companies with their matched rules.
        """
        errors = RiskService.validate_screening_spec(spec)
        if errors:
            raise ValueError(f"Invalid screening specification: {', '.join(errors)}")

        results: List[ScreeningResult] = []

        for company_data in companies_data:
            matched_rules: List[str] = []
            rule_details: Dict[str, Any] = {}
            metric_values: Dict[str, Any] = {}
            all_matched = True if spec.compound_operator == "AND" else False

            for rule in spec.rules:
                matched = RiskService.evaluate_screening_rule(rule, company_data)
                rule_key = rule.metric_name or rule.rule_type
                rule_details[rule_key] = {
                    "matched": matched,
                    "operator": rule.operator,
                    "threshold_value": rule.threshold_value,
                }

                if rule.metric_name:
                    metric_values[rule.metric_name] = data_get(
                        data=company_data,
                        key=rule.metric_name,
                    )

                if matched:
                    matched_rules.append(rule_key)

                if spec.compound_operator == "AND":
                    if not matched:
                        all_matched = False
                        break
                else:  # OR
                    if matched:
                        all_matched = True

            if all_matched:
                results.append(ScreeningResult(
                    company_id=company_data.get("company_id", ""),
                    ticker=company_data.get("ticker", ""),
                    company_name=company_data.get("company_name", ""),
                    sector=company_data.get("sector"),
                    industry=company_data.get("industry"),
                    matched_rules=matched_rules,
                    rule_details=rule_details,
                    metric_values=metric_values,
                    match_score=len(matched_rules) / max(len(spec.rules), 1),
                ))

        # Sort by match_score descending
        results.sort(key=lambda r: r.match_score, reverse=True)

        # Apply pagination
        offset = spec.offset or 0
        limit = spec.limit or 50
        paginated = results[offset:offset + limit]

        return paginated


def data_get(data: Dict[str, Any], key: str) -> Any:
    """Get a value from nested dict using dot notation."""
    keys = key.split(".")
    val = data
    for k in keys:
        if isinstance(val, dict) and k in val:
            val = val[k]
        else:
            return None
    return val
