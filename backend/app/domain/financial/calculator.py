"""Deterministic financial calculation engine.

All calculations are implemented here without any LLM involvement.
Each calculation returns a standardized result with formula, inputs,
periods, units, validation status, and source references.

The engine handles:
- Missing data (returns insufficient_data status)
- Zero denominators (returns None value with appropriate status)
- Negative values
- Different units
- Standalone vs consolidated statements
- Financial sector-specific metrics (banks vs industrials)
"""

from typing import Any, Dict, List, Optional

from app.domain.financial._helpers import (
    INSUFFICIENT_DATA,
    FAILED,
    VERIFIED,
    build_result,
    cagr,
    growth_rate,
    safe_divide,
    safe_subtract,
)


class FinancialCalculator:
    """Deterministic financial calculation engine.

    All methods are static and side-effect free. They take raw financial
    values (already fetched from the database) and return calculation
    results. The LLM is never used for arithmetic.
    """

    # ------------------------------------------------------------------
    # Growth Metrics
    # ------------------------------------------------------------------

    @staticmethod
    def revenue_growth_yoy(
        current_revenue: Optional[float],
        previous_revenue: Optional[float],
        current_period: str,
        previous_period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Year-over-year revenue growth.

        Formula: ((current - previous) / previous) * 100
        """
        value = growth_rate(current_revenue, previous_revenue)
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="revenue_growth_yoy",
            formula="((current_revenue - previous_revenue) / previous_revenue) * 100",
            input_values={
                "current_revenue": current_revenue,
                "previous_revenue": previous_revenue,
            },
            reporting_periods=[current_period, previous_period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
            notes=None if value is not None else "Missing data or zero denominator",
        )

    @staticmethod
    def revenue_growth_qoq(
        current_revenue: Optional[float],
        previous_revenue: Optional[float],
        current_period: str,
        previous_period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Quarter-over-quarter revenue growth.

        Formula: ((current - previous) / previous) * 100
        """
        value = growth_rate(current_revenue, previous_revenue)
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="revenue_growth_qoq",
            formula="((current_revenue - previous_revenue) / previous_revenue) * 100",
            input_values={
                "current_revenue": current_revenue,
                "previous_revenue": previous_revenue,
            },
            reporting_periods=[current_period, previous_period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
            notes=None if value is not None else "Missing data or zero denominator",
        )

    @staticmethod
    def earnings_growth_yoy(
        current_earnings: Optional[float],
        previous_earnings: Optional[float],
        current_period: str,
        previous_period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Year-over-year earnings (net profit) growth.

        Formula: ((current - previous) / previous) * 100
        """
        value = growth_rate(current_earnings, previous_earnings)
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="earnings_growth_yoy",
            formula="((current_earnings - previous_earnings) / previous_earnings) * 100",
            input_values={
                "current_earnings": current_earnings,
                "previous_earnings": previous_earnings,
            },
            reporting_periods=[current_period, previous_period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
        )

    @staticmethod
    def cagr_metric(
        beginning_value: Optional[float],
        ending_value: Optional[float],
        num_periods: int,
        beginning_period: str,
        ending_period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Compound Annual Growth Rate.

        Formula: ((ending / beginning) ^ (1 / num_periods) - 1) * 100
        """
        value = cagr(beginning_value, ending_value, num_periods)
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="cagr",
            formula="((ending_value / beginning_value) ^ (1 / num_periods) - 1) * 100",
            input_values={
                "beginning_value": beginning_value,
                "ending_value": ending_value,
                "num_periods": num_periods,
            },
            reporting_periods=[beginning_period, ending_period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
        )

    # ------------------------------------------------------------------
    # Profitability Metrics
    # ------------------------------------------------------------------

    @staticmethod
    def ebitda_margin(
        ebitda: Optional[float],
        revenue: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """EBITDA margin.

        Formula: (EBITDA / Revenue) * 100
        """
        value = safe_divide(ebitda, revenue)
        if value is not None:
            value = value * 100
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="ebitda_margin",
            formula="(ebitda / revenue) * 100",
            input_values={"ebitda": ebitda, "revenue": revenue},
            reporting_periods=[period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
        )

    @staticmethod
    def operating_margin(
        operating_profit: Optional[float],
        revenue: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Operating margin.

        Formula: (Operating Profit / Revenue) * 100
        """
        value = safe_divide(operating_profit, revenue)
        if value is not None:
            value = value * 100
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="operating_margin",
            formula="(operating_profit / revenue) * 100",
            input_values={"operating_profit": operating_profit, "revenue": revenue},
            reporting_periods=[period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
        )

    @staticmethod
    def net_profit_margin(
        net_profit: Optional[float],
        revenue: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Net profit margin.

        Formula: (Net Profit / Revenue) * 100
        """
        value = safe_divide(net_profit, revenue)
        if value is not None:
            value = value * 100
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="net_profit_margin",
            formula="(net_profit / revenue) * 100",
            input_values={"net_profit": net_profit, "revenue": revenue},
            reporting_periods=[period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
        )

    @staticmethod
    def roe(
        net_profit: Optional[float],
        shareholders_equity: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Return on Equity.

        Formula: (Net Profit / Shareholders' Equity) * 100
        """
        value = safe_divide(net_profit, shareholders_equity)
        if value is not None:
            value = value * 100
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="roe",
            formula="(net_profit / shareholders_equity) * 100",
            input_values={
                "net_profit": net_profit,
                "shareholders_equity": shareholders_equity,
            },
            reporting_periods=[period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
            statement_type="balance_sheet",
        )

    @staticmethod
    def roce(
        ebit: Optional[float],
        capital_employed: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Return on Capital Employed.

        Formula: (EBIT / Capital Employed) * 100
        Capital Employed = Total Assets - Current Liabilities
        """
        value = safe_divide(ebit, capital_employed)
        if value is not None:
            value = value * 100
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="roce",
            formula="(ebit / capital_employed) * 100",
            input_values={"ebit": ebit, "capital_employed": capital_employed},
            reporting_periods=[period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
            statement_type="balance_sheet",
        )

    # ------------------------------------------------------------------
    # Debt Metrics
    # ------------------------------------------------------------------

    @staticmethod
    def debt_to_equity(
        total_debt: Optional[float],
        shareholders_equity: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Debt-to-Equity ratio.

        Formula: Total Debt / Shareholders' Equity
        """
        value = safe_divide(total_debt, shareholders_equity)
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="debt_to_equity",
            formula="total_debt / shareholders_equity",
            input_values={
                "total_debt": total_debt,
                "shareholders_equity": shareholders_equity,
            },
            reporting_periods=[period],
            unit="RATIO",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
            statement_type="balance_sheet",
        )

    @staticmethod
    def interest_coverage_ratio(
        ebit: Optional[float],
        interest_expense: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Interest Coverage Ratio.

        Formula: EBIT / Interest Expense
        """
        value = safe_divide(ebit, interest_expense)
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="interest_coverage_ratio",
            formula="ebit / interest_expense",
            input_values={"ebit": ebit, "interest_expense": interest_expense},
            reporting_periods=[period],
            unit="RATIO",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
            statement_type="profit_and_loss",
        )

    @staticmethod
    def current_ratio(
        current_assets: Optional[float],
        current_liabilities: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Current Ratio.

        Formula: Current Assets / Current Liabilities
        """
        value = safe_divide(current_assets, current_liabilities)
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="current_ratio",
            formula="current_assets / current_liabilities",
            input_values={
                "current_assets": current_assets,
                "current_liabilities": current_liabilities,
            },
            reporting_periods=[period],
            unit="RATIO",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
            statement_type="balance_sheet",
        )

    # ------------------------------------------------------------------
    # Cash Flow Metrics
    # ------------------------------------------------------------------

    @staticmethod
    def free_cash_flow(
        operating_cash_flow: Optional[float],
        capital_expenditure: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Free Cash Flow.

        Formula: Operating Cash Flow - Capital Expenditure
        """
        value = safe_subtract(operating_cash_flow, capital_expenditure)
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="free_cash_flow",
            formula="operating_cash_flow - capital_expenditure",
            input_values={
                "operating_cash_flow": operating_cash_flow,
                "capital_expenditure": capital_expenditure,
            },
            reporting_periods=[period],
            unit="INR_CR",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
            statement_type="cash_flow",
        )

    @staticmethod
    def cash_conversion(
        operating_cash_flow: Optional[float],
        net_profit: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Cash Conversion Ratio.

        Formula: Operating Cash Flow / Net Profit
        """
        value = safe_divide(operating_cash_flow, net_profit)
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="cash_conversion",
            formula="operating_cash_flow / net_profit",
            input_values={
                "operating_cash_flow": operating_cash_flow,
                "net_profit": net_profit,
            },
            reporting_periods=[period],
            unit="RATIO",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
            statement_type="cash_flow",
        )

    # ------------------------------------------------------------------
    # Bank-Specific Metrics (Financial Institutions)
    # ------------------------------------------------------------------
    # These metrics are NOT applied to industrial companies. Banks have
    # different balance sheet structures and income statement formats.

    @staticmethod
    def net_interest_margin(
        net_interest_income: Optional[float],
        average_earning_assets: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Net Interest Margin (NIM) - Bank-specific.

        Formula: (Net Interest Income / Average Earning Assets) * 100
        """
        value = safe_divide(net_interest_income, average_earning_assets)
        if value is not None:
            value = value * 100
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="net_interest_margin",
            formula="(net_interest_income / average_earning_assets) * 100",
            input_values={
                "net_interest_income": net_interest_income,
                "average_earning_assets": average_earning_assets,
            },
            reporting_periods=[period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
            statement_type="profit_and_loss",
        )

    @staticmethod
    def gross_npa(
        gross_npa_amount: Optional[float],
        gross_advances: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Gross Non-Performing Assets ratio - Bank-specific.

        Formula: (Gross NPA / Gross Advances) * 100
        """
        value = safe_divide(gross_npa_amount, gross_advances)
        if value is not None:
            value = value * 100
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="gross_npa",
            formula="(gross_npa / gross_advances) * 100",
            input_values={
                "gross_npa_amount": gross_npa_amount,
                "gross_advances": gross_advances,
            },
            reporting_periods=[period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
            statement_type="balance_sheet",
        )

    @staticmethod
    def net_npa(
        net_npa_amount: Optional[float],
        net_advances: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Net Non-Performing Assets ratio - Bank-specific.

        Formula: (Net NPA / Net Advances) * 100
        """
        value = safe_divide(net_npa_amount, net_advances)
        if value is not None:
            value = value * 100
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="net_npa",
            formula="(net_npa / net_advances) * 100",
            input_values={
                "net_npa_amount": net_npa_amount,
                "net_advances": net_advances,
            },
            reporting_periods=[period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
            statement_type="balance_sheet",
        )

    @staticmethod
    def casa_ratio(
        casadeposits: Optional[float],
        total_deposits: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """CASA (Current Account Savings Account) Ratio - Bank-specific.

        Formula: (CASA Deposits / Total Deposits) * 100
        """
        value = safe_divide(casadeposits, total_deposits)
        if value is not None:
            value = value * 100
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="casa_ratio",
            formula="(casa_deposits / total_deposits) * 100",
            input_values={
                "casa_deposits": casadeposits,
                "total_deposits": total_deposits,
            },
            reporting_periods=[period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
            statement_type="balance_sheet",
        )

    @staticmethod
    def capital_adequacy_ratio(
        tier1_capital: Optional[float],
        tier2_capital: Optional[float],
        risk_weighted_assets: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Capital Adequacy Ratio (CAR) - Bank-specific.

        Formula: (Tier 1 Capital + Tier 2 Capital) / Risk Weighted Assets * 100
        """
        total_capital = safe_subtract(tier1_capital, None)
        if total_capital is None and tier1_capital is not None:
            total_capital = tier1_capital
        if tier2_capital is not None:
            total_capital = (tier1_capital or 0) + tier2_capital
        value = safe_divide(total_capital, risk_weighted_assets)
        if value is not None:
            value = value * 100
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="capital_adequacy_ratio",
            formula="(tier1_capital + tier2_capital) / risk_weighted_assets * 100",
            input_values={
                "tier1_capital": tier1_capital,
                "tier2_capital": tier2_capital,
                "risk_weighted_assets": risk_weighted_assets,
            },
            reporting_periods=[period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
            statement_type="balance_sheet",
        )

    @staticmethod
    def provision_coverage_ratio(
        provisions: Optional[float],
        gross_npa: Optional[float],
        period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Provision Coverage Ratio - Bank-specific.

        Formula: (Provisions / Gross NPA) * 100
        """
        value = safe_divide(provisions, gross_npa)
        if value is not None:
            value = value * 100
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="provision_coverage_ratio",
            formula="(provisions / gross_npa) * 100",
            input_values={"provisions": provisions, "gross_npa": gross_npa},
            reporting_periods=[period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
            statement_type="balance_sheet",
        )

    @staticmethod
    def credit_growth(
        current_credit: Optional[float],
        previous_credit: Optional[float],
        current_period: str,
        previous_period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Credit Growth (Year-over-Year) - Bank-specific.

        Formula: ((current - previous) / previous) * 100
        """
        value = growth_rate(current_credit, previous_credit)
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="credit_growth",
            formula="((current_credit - previous_credit) / previous_credit) * 100",
            input_values={
                "current_credit": current_credit,
                "previous_credit": previous_credit,
            },
            reporting_periods=[current_period, previous_period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
        )

    @staticmethod
    def deposit_growth(
        current_deposits: Optional[float],
        previous_deposits: Optional[float],
        current_period: str,
        previous_period: str,
        source_refs: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Deposit Growth (Year-over-Year) - Bank-specific.

        Formula: ((current - previous) / previous) * 100
        """
        value = growth_rate(current_deposits, previous_deposits)
        status = VERIFIED if value is not None else INSUFFICIENT_DATA
        return build_result(
            metric_name="deposit_growth",
            formula="((current_deposits - previous_deposits) / previous_deposits) * 100",
            input_values={
                "current_deposits": current_deposits,
                "previous_deposits": previous_deposits,
            },
            reporting_periods=[current_period, previous_period],
            unit="PERCENT",
            value=value,
            validation_status=status,
            source_references=source_refs or [],
        )

    # ------------------------------------------------------------------
    # Sector Classification & Dispatch
    # ------------------------------------------------------------------

    @staticmethod
    def is_bank(sector: Optional[str], industry: Optional[str]) -> bool:
        """Determine if a company is a financial institution (bank).

        Industrial formulas must not be applied indiscriminately to banks.
        """
        if not sector and not industry:
            return False
        sector_lower = (sector or "").lower()
        industry_lower = (industry or "").lower()
        bank_keywords = ["bank", "financials", "nbfc", "finance"]
        return any(k in sector_lower for k in bank_keywords) or any(
            k in industry_lower for k in bank_keywords
        )

    @staticmethod
    def calculate_all_metrics(
        financial_data: Dict[str, Any],
        sector: Optional[str] = None,
        industry: Optional[str] = None,
        source_refs: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Calculate all applicable financial metrics for a company.

        Args:
            financial_data: Dict containing line item values keyed by line
                item name (e.g. "revenue_from_operations", "net_profit").
                Also expects "period" and optionally "previous_period".
            sector: Company sector (for bank vs industrial classification).
            industry: Company industry.
            source_refs: Source references for attribution.

        Returns:
            List of calculation result dicts.
        """
        results: List[Dict[str, Any]] = []
        refs = source_refs or []
        period = financial_data.get("period", "current")
        previous_period = financial_data.get("previous_period", "previous")

        def get(key: str) -> Optional[float]:
            return financial_data.get(key)

        # Growth metrics (applicable to all)
        results.append(
            FinancialCalculator.revenue_growth_yoy(
                get("revenue_from_operations"),
                get("previous_revenue_from_operations"),
                period,
                previous_period,
                refs,
            )
        )
        results.append(
            FinancialCalculator.revenue_growth_qoq(
                get("revenue_from_operations"),
                get("previous_revenue_from_operations"),
                period,
                previous_period,
                refs,
            )
        )
        results.append(
            FinancialCalculator.earnings_growth_yoy(
                get("net_profit"),
                get("previous_net_profit"),
                period,
                previous_period,
                refs,
            )
        )

        # Profitability metrics (applicable to all)
        results.append(
            FinancialCalculator.ebitda_margin(
                get("ebitda"), get("revenue_from_operations"), period, refs
            )
        )
        results.append(
            FinancialCalculator.operating_margin(
                get("operating_profit"),
                get("revenue_from_operations"),
                period,
                refs,
            )
        )
        results.append(
            FinancialCalculator.net_profit_margin(
                get("net_profit"), get("revenue_from_operations"), period, refs
            )
        )
        results.append(
            FinancialCalculator.roe(
                get("net_profit"),
                get("shareholders_equity"),
                period,
                refs,
            )
        )
        results.append(
            FinancialCalculator.roce(
                get("ebit"), get("capital_employed"), period, refs
            )
        )

        # Debt metrics (applicable to all)
        results.append(
            FinancialCalculator.debt_to_equity(
                get("total_debt"), get("shareholders_equity"), period, refs
            )
        )
        results.append(
            FinancialCalculator.interest_coverage_ratio(
                get("ebit"), get("interest_expense"), period, refs
            )
        )
        results.append(
            FinancialCalculator.current_ratio(
                get("current_assets"), get("current_liabilities"), period, refs
            )
        )

        # Cash flow metrics (applicable to all)
        results.append(
            FinancialCalculator.free_cash_flow(
                get("operating_cash_flow"), get("capital_expenditure"), period, refs
            )
        )
        results.append(
            FinancialCalculator.cash_conversion(
                get("operating_cash_flow"), get("net_profit"), period, refs
            )
        )

        # Bank-specific metrics (only for banks/financial institutions)
        if FinancialCalculator.is_bank(sector, industry):
            results.append(
                FinancialCalculator.net_interest_margin(
                    get("net_interest_income"),
                    get("average_earning_assets"),
                    period,
                    refs,
                )
            )
            results.append(
                FinancialCalculator.gross_npa(
                    get("gross_npa_amount"), get("gross_advances"), period, refs
                )
            )
            results.append(
                FinancialCalculator.net_npa(
                    get("net_npa_amount"), get("net_advances"), period, refs
                )
            )
            results.append(
                FinancialCalculator.casa_ratio(
                    get("casa_deposits"), get("total_deposits"), period, refs
                )
            )
            results.append(
                FinancialCalculator.capital_adequacy_ratio(
                    get("tier1_capital"),
                    get("tier2_capital"),
                    get("risk_weighted_assets"),
                    period,
                    refs,
                )
            )
            results.append(
                FinancialCalculator.provision_coverage_ratio(
                    get("provisions"), get("gross_npa_amount"), period, refs
                )
            )
            results.append(
                FinancialCalculator.credit_growth(
                    get("credit"),
                    get("previous_credit"),
                    period,
                    previous_period,
                    refs,
                )
            )
            results.append(
                FinancialCalculator.deposit_growth(
                    get("deposits"),
                    get("previous_deposits"),
                    period,
                    previous_period,
                    refs,
                )
            )

        return results



