"""Authoritative deterministic Python calculation engine for all 27 SmartMoney tools."""

from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from backend.schemas.calculators import (
    BudgetCalcRequest,
    CAGRCalcRequest,
    CarLoanCalcRequest,
    CompoundInterestCalcRequest,
    CreditCardInterestCalcRequest,
    DividendIncomeCalcRequest,
    EMICalcRequest,
    EPFCalcRequest,
    EducationLoanCalcRequest,
    EmergencyFundCalcRequest,
    ExpenseImpactCalcRequest,
    FinancialGoalsCalcRequest,
    FixedDepositCalcRequest,
    HomeLoanCalcRequest,
    IncomeTaxCalcRequest,
    InflationCalcRequest,
    LumpsumCalcRequest,
    NetWorthCalcRequest,
    PrepaymentCalcRequest,
    ROICalcRequest,
    RecurringDepositCalcRequest,
    RetirementCalcRequest,
    SIPCalcRequest,
    SWPCalcRequest,
    SalaryAllocationCalcRequest,
    StepUpSIPCalcRequest,
    TakeHomeSalaryCalcRequest,
)
from backend.utils.decimal_math import HUNDRED, ONE, TWELVE, ZERO, dec_pow, money_float, round_money, round_rate, to_decimal


class RuleUnavailableError(ValueError):
    """Raised when official tax or statutory rules for a requested FY are unavailable."""

    def __init__(self, tool: str, financial_year: str, missing_details: str):
        self.tool = tool
        self.financial_year = financial_year
        self.missing_details = missing_details
        super().__init__(
            f"{tool} is disabled for FY {financial_year}: {missing_details}"
        )


def _compute_emi_decimal(principal: Decimal, annual_rate_pct: Decimal, months: int) -> Decimal:
    """Compute monthly EMI using exact Decimal math, handling 0% interest."""
    if months <= 0:
        raise ValueError("Loan tenure in months must be greater than zero.")
    if annual_rate_pct == ZERO:
        return principal / Decimal(months)
    monthly_rate = annual_rate_pct / (TWELVE * HUNDRED)
    factor = dec_pow(ONE + monthly_rate, months)
    return (principal * monthly_rate * factor) / (factor - ONE)


def _amortization_schedule(
    principal: Decimal, annual_rate_pct: Decimal, months: int, max_monthly_rows: int = 120
) -> Tuple[Decimal, List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Generate monthly and yearly amortization schedules."""
    emi_raw = _compute_emi_decimal(principal, annual_rate_pct, months)
    monthly_rate = annual_rate_pct / (TWELVE * HUNDRED)
    balance = principal
    total_interest = ZERO
    monthly_rows: List[Dict[str, Any]] = []
    yearly_rows: List[Dict[str, Any]] = []

    yr_principal = ZERO
    yr_interest = ZERO

    for m in range(1, months + 1):
        interest_comp = balance * monthly_rate
        if m == months or (emi_raw - interest_comp) >= balance:
            principal_comp = balance
            payment = principal_comp + interest_comp
            balance = ZERO
        else:
            payment = emi_raw
            principal_comp = payment - interest_comp
            balance -= principal_comp

        total_interest += interest_comp
        yr_principal += principal_comp
        yr_interest += interest_comp

        if m <= max_monthly_rows:
            monthly_rows.append(
                {
                    "month": m,
                    "emi": money_float(payment),
                    "principal_paid": money_float(principal_comp),
                    "interest_paid": money_float(interest_comp),
                    "ending_balance": money_float(balance),
                }
            )

        if m % 12 == 0 or m == months:
            year_idx = (m - 1) // 12 + 1
            yearly_rows.append(
                {
                    "year": year_idx,
                    "principal_paid": money_float(yr_principal),
                    "interest_paid": money_float(yr_interest),
                    "total_paid": money_float(yr_principal + yr_interest),
                    "ending_balance": money_float(balance),
                }
            )
            yr_principal = ZERO
            yr_interest = ZERO

    return total_interest, monthly_rows, yearly_rows


# ---------------------------------------------------------------------------
# SHARED API CONTRACT CALCULATORS (EMI, EXPENSE IMPACT, INFLATION, BUDGET, SIP)
# ---------------------------------------------------------------------------

def calculate_emi(req: EMICalcRequest) -> Dict[str, Any]:
    """Calculate loan EMI before and after an annual rate change (percentage points)."""
    p = to_decimal(req.principal)
    r1 = to_decimal(req.annual_rate)
    delta = to_decimal(req.rate_change)
    r2 = r1 + delta
    if r2 < ZERO:
        raise ValueError("Adjusted annual interest rate cannot be negative.")

    emi1_raw = _compute_emi_decimal(p, r1, req.months)
    emi2_raw = _compute_emi_decimal(p, r2, req.months)

    prev_emi = round_money(emi1_raw)
    new_emi = round_money(emi2_raw)
    monthly_diff = round_money(new_emi - prev_emi)

    remaining_diff = round_money(monthly_diff * Decimal(req.months))
    annualized_diff = round_money(monthly_diff * TWELVE)
    annual_diff = remaining_diff if req.months < 12 else annualized_diff

    prev_interest, prev_monthly, prev_yearly = _amortization_schedule(p, r1, req.months)
    new_interest, new_monthly, new_yearly = _amortization_schedule(p, r2, req.months)

    assumptions = [
        "Fixed reducing-balance monthly compounding (monthly rate = annual rate / 12).",
        "EMI paid at the end of each month; zero prepayment or processing fee assumed.",
        (
            f"Remaining tenure is {req.months} months (< 12 months): annual_difference reflects the actual remaining-tenure total impact ({money_float(remaining_diff)}), while annualized_monthly_difference shows the 12-month run-rate ({money_float(annualized_diff)})."
            if req.months < 12
            else "annual_difference equals 12 x monthly_difference over a full 12-month period."
        ),
    ]

    return {
        "previous_emi": money_float(prev_emi),
        "new_emi": money_float(new_emi),
        "monthly_difference": money_float(monthly_diff),
        "annual_difference": money_float(annual_diff),
        "annualized_monthly_difference": money_float(annualized_diff),
        "remaining_months_difference": money_float(remaining_diff),
        "previous_total_interest": money_float(prev_interest),
        "new_total_interest": money_float(new_interest),
        "total_interest_difference": money_float(new_interest - prev_interest),
        "total_payment_before": money_float(p + prev_interest),
        "total_payment_after": money_float(p + new_interest),
        "principal": money_float(p),
        "months": req.months,
        "previous_rate": float(round_rate(r1)),
        "new_rate": float(round_rate(r2)),
        "assumptions": assumptions,
        "formula": "EMI = P * r * (1 + r)^n / ((1 + r)^n - 1), where r = annual_rate / (12 * 100); at 0% rate, EMI = P / n.",
        "yearly_breakdown": new_yearly,
        "previous_yearly_breakdown": prev_yearly,
        "monthly_schedule": new_monthly,
        "chart_data": {
            "composition": {
                "labels": ["Principal", "Previous Interest", "New Interest"],
                "values": [money_float(p), money_float(prev_interest), money_float(new_interest)],
            },
            "yearly": {
                "labels": [f"Year {row['year']}" for row in new_yearly],
                "principal_paid": [row["principal_paid"] for row in new_yearly],
                "interest_paid": [row["interest_paid"] for row in new_yearly],
                "ending_balance": [row["ending_balance"] for row in new_yearly],
            },
        },
    }


def calculate_expense_impact(req: ExpenseImpactCalcRequest) -> Dict[str, Any]:
    """Calculate monthly and annual rupee impact of an expense percentage change."""
    prev = to_decimal(req.monthly_expense)
    pct = to_decimal(req.percentage_change)
    new = round_money(prev * (ONE + pct / HUNDRED))
    monthly_diff = round_money(new - prev)
    annual_diff = round_money(monthly_diff * TWELVE)

    return {
        "previous_expense": money_float(prev),
        "new_expense": money_float(new),
        "monthly_difference": money_float(monthly_diff),
        "annual_difference": money_float(annual_diff),
        "previous_annual_expense": money_float(prev * TWELVE),
        "new_annual_expense": money_float(new * TWELVE),
        "percentage_change": float(round_rate(pct)),
        "assumptions": [
            "Assumes percentage change applies immediately and uniformly across all 12 months.",
            "Does not compound inflation within the 12-month window.",
        ],
        "formula": "New Expense = Monthly Expense * (1 + Percentage Change / 100); Annual Difference = Monthly Difference * 12.",
        "chart_data": {
            "labels": ["Previous Monthly", "New Monthly", "Previous Annual", "New Annual"],
            "values": [
                money_float(prev),
                money_float(new),
                money_float(prev * TWELVE),
                money_float(new * TWELVE),
            ],
        },
    }


def calculate_inflation(req: InflationCalcRequest) -> Dict[str, Any]:
    """Calculate future cost and purchasing power erosion over years."""
    current = to_decimal(req.current_amount)
    rate = to_decimal(req.annual_inflation) / HUNDRED
    if rate <= Decimal("-1"):
        raise ValueError("Annual inflation rate cannot be -100% or lower.")

    yearly_breakdown: List[Dict[str, Any]] = []
    for y in range(1, req.years + 1):
        factor = dec_pow(ONE + rate, y)
        future_y = round_money(current * factor)
        power_y = round_money(current / factor) if factor != ZERO else ZERO
        yearly_breakdown.append(
            {
                "year": y,
                "future_cost": money_float(future_y),
                "purchasing_power": money_float(power_y),
                "cumulative_erosion": money_float(current - power_y),
            }
        )

    final_factor = dec_pow(ONE + rate, req.years)
    future_cost = round_money(current * final_factor)
    purchasing_power = round_money(current / final_factor)
    difference = round_money(future_cost - current)

    return {
        "current_amount": money_float(current),
        "future_cost": money_float(future_cost),
        "difference": money_float(difference),
        "purchasing_power": money_float(purchasing_power),
        "annual_inflation": float(round_rate(req.annual_inflation)),
        "years": req.years,
        "yearly_breakdown": yearly_breakdown,
        "assumptions": [
            "Assumes constant annual compounding of inflation across the selected horizon.",
            "At 0% inflation, future cost and purchasing power remain identical to current amount.",
        ],
        "formula": "Future Cost = Amount * (1 + i)^n; Purchasing Power = Amount / (1 + i)^n.",
        "chart_data": {
            "labels": [f"Year {row['year']}" for row in yearly_breakdown],
            "future_cost": [row["future_cost"] for row in yearly_breakdown],
            "purchasing_power": [row["purchasing_power"] for row in yearly_breakdown],
        },
    }


def calculate_budget(req: BudgetCalcRequest) -> Dict[str, Any]:
    """Calculate monthly remaining balance, ratios, and annual surplus/deficit."""
    income = to_decimal(req.monthly_income)
    expenses = to_decimal(req.monthly_expenses)
    investments = to_decimal(req.monthly_investments)

    remaining = round_money(income - expenses - investments)
    annual_remaining = round_money(remaining * TWELVE)

    if income == ZERO:
        expense_ratio = ZERO
        investment_ratio = ZERO
        savings_ratio = ZERO
        assumptions = [
            "Monthly income is ₹0.00; expense and investment ratios are set to 0.00% to prevent division by zero.",
            "Negative remaining balance indicates monthly cash outflow covered by existing savings or debt.",
        ]
    else:
        expense_ratio = round_rate((expenses / income) * HUNDRED)
        investment_ratio = round_rate((investments / income) * HUNDRED)
        savings_ratio = round_rate((remaining / income) * HUNDRED)
        assumptions = [
            "Remaining Balance = Monthly Income - Monthly Expenses - Monthly Investments.",
            "Ratios are computed as percentages of Monthly Income.",
        ]

    return {
        "monthly_income": money_float(income),
        "monthly_expenses": money_float(expenses),
        "monthly_investments": money_float(investments),
        "remaining_balance": money_float(remaining),
        "expense_ratio": float(expense_ratio),
        "investment_ratio": float(investment_ratio),
        "savings_ratio": float(savings_ratio),
        "annual_remaining_balance": money_float(annual_remaining),
        "assumptions": assumptions,
        "formula": "Remaining Balance = Income - Expenses - Investments; Ratio (%) = (Component / Income) * 100.",
        "chart_data": {
            "labels": ["Expenses", "Investments", "Remaining Balance"],
            "values": [
                money_float(expenses),
                money_float(investments),
                max(0.0, money_float(remaining)),
            ],
        },
    }


def calculate_sip(req: SIPCalcRequest) -> Dict[str, Any]:
    """Calculate SIP or Step-Up SIP supporting zero, negative, and beginning/end timing."""
    monthly_inv = to_decimal(req.monthly_investment)
    annual_ret = to_decimal(req.annual_return)
    step_up = to_decimal(req.step_up_percent) / HUNDRED
    monthly_rate = annual_ret / (TWELVE * HUNDRED)

    if monthly_rate <= Decimal("-1"):
        raise ValueError("Monthly return rate cannot be -100% or lower.")

    total_months = req.years * 12
    balance = ZERO
    total_invested = ZERO
    yearly_breakdown: List[Dict[str, Any]] = []

    current_sip = monthly_inv
    yr_invested = ZERO

    for m in range(1, total_months + 1):
        if m > 1 and (m - 1) % 12 == 0 and step_up > ZERO:
            current_sip = current_sip * (ONE + step_up)

        if req.timing == "beginning":
            balance = (balance + current_sip) * (ONE + monthly_rate)
        else:
            balance = balance * (ONE + monthly_rate) + current_sip

        total_invested += current_sip
        yr_invested += current_sip

        if m % 12 == 0:
            year_idx = m // 12
            yearly_breakdown.append(
                {
                    "year": year_idx,
                    "monthly_sip": money_float(current_sip),
                    "annual_invested": money_float(yr_invested),
                    "cumulative_invested": money_float(total_invested),
                    "portfolio_value": money_float(balance),
                    "wealth_gained": money_float(balance - total_invested),
                }
            )
            yr_invested = ZERO

    final_value = round_money(balance)
    invested_rounded = round_money(total_invested)
    wealth_gained = round_money(final_value - invested_rounded)

    return {
        "monthly_investment": money_float(monthly_inv),
        "total_invested": money_float(invested_rounded),
        "estimated_returns": money_float(wealth_gained),
        "maturity_value": money_float(final_value),
        "annual_return": float(round_rate(annual_ret)),
        "years": req.years,
        "timing": req.timing,
        "step_up_percent": float(round_rate(req.step_up_percent)),
        "yearly_breakdown": yearly_breakdown,
        "assumptions": [
            f"Deposits occur at the {req.timing} of each month.",
            "Monthly compounding uses nominal monthly rate = annual return / 12.",
            "Returns are illustrative only and not guaranteed.",
        ],
        "formula": (
            "End-of-month SIP: FV = P * [((1 + r)^n - 1) / r]; "
            "Beginning-of-month multiplies by (1 + r). At 0% return, FV = sum of deposits."
        ),
        "chart_data": {
            "composition": {
                "labels": ["Invested Amount", "Estimated Returns"],
                "values": [money_float(invested_rounded), money_float(wealth_gained)],
            },
            "yearly": {
                "labels": [f"Year {row['year']}" for row in yearly_breakdown],
                "invested": [row["cumulative_invested"] for row in yearly_breakdown],
                "total_value": [row["portfolio_value"] for row in yearly_breakdown],
            },
        },
    }


def calculate_step_up_sip(req: StepUpSIPCalcRequest) -> Dict[str, Any]:
    """Calculate annual step-up SIP separating base deposits, step-up deposits, and returns."""
    sip_req = SIPCalcRequest(
        monthly_investment=req.monthly_investment,
        annual_return=req.annual_return,
        years=req.years,
        timing=req.timing,
        step_up_percent=req.step_up_percent,
    )
    res = calculate_sip(sip_req)

    flat_res = calculate_sip(
        SIPCalcRequest(
            monthly_investment=req.monthly_investment,
            annual_return=req.annual_return,
            years=req.years,
            timing=req.timing,
            step_up_percent=0.0,
        )
    )
    extra_deposits = round_money(to_decimal(res["total_invested"]) - to_decimal(flat_res["total_invested"]))
    extra_returns = round_money(
        to_decimal(res["estimated_returns"]) - to_decimal(flat_res["estimated_returns"])
    )
    res["flat_sip_maturity_value"] = flat_res["maturity_value"]
    res["extra_deposits_from_step_up"] = money_float(extra_deposits)
    res["extra_returns_from_step_up"] = money_float(extra_returns)
    return res


def calculate_lumpsum(req: LumpsumCalcRequest) -> Dict[str, Any]:
    """Calculate lumpsum investment growth with configurable compounding."""
    p = to_decimal(req.principal)
    r = to_decimal(req.annual_return) / HUNDRED
    freq_map = {"annual": 1, "quarterly": 4, "monthly": 12}
    n = freq_map[req.compounding]
    if r / Decimal(n) <= Decimal("-1"):
        raise ValueError("Effective periodic return cannot be -100% or lower.")

    yearly_breakdown: List[Dict[str, Any]] = []
    for y in range(1, req.years + 1):
        val = round_money(p * dec_pow(ONE + r / Decimal(n), n * y))
        yearly_breakdown.append(
            {
                "year": y,
                "invested_amount": money_float(p),
                "portfolio_value": money_float(val),
                "wealth_gained": money_float(val - p),
            }
        )

    maturity = round_money(p * dec_pow(ONE + r / Decimal(n), n * req.years))
    gain = round_money(maturity - p)
    return {
        "principal": money_float(p),
        "estimated_returns": money_float(gain),
        "maturity_value": money_float(maturity),
        "compounding": req.compounding,
        "years": req.years,
        "yearly_breakdown": yearly_breakdown,
        "assumptions": [f"Compounded {req.compounding} ({n}x/year). Market returns are not guaranteed."],
        "formula": "FV = P * (1 + r / n)^(n * t)",
        "chart_data": {
            "composition": {"labels": ["Principal", "Estimated Returns"], "values": [money_float(p), money_float(gain)]},
            "yearly": {
                "labels": [f"Year {row['year']}" for row in yearly_breakdown],
                "invested": [row["invested_amount"] for row in yearly_breakdown],
                "total_value": [row["portfolio_value"] for row in yearly_breakdown],
            },
        },
    }


def calculate_swp(req: SWPCalcRequest) -> Dict[str, Any]:
    """Calculate Systematic Withdrawal Plan with exact corpus depletion tracking."""
    corpus = to_decimal(req.initial_corpus)
    withdrawal = to_decimal(req.monthly_withdrawal)
    monthly_rate = to_decimal(req.annual_return) / (TWELVE * HUNDRED)
    if monthly_rate <= Decimal("-1"):
        raise ValueError("Monthly return cannot be -100% or lower.")

    total_months = req.years * 12
    balance = corpus
    total_withdrawn = ZERO
    depleted_month: Optional[int] = None
    yearly_breakdown: List[Dict[str, Any]] = []
    yr_withdrawn = ZERO

    for m in range(1, total_months + 1):
        actual_w = ZERO
        if balance > ZERO:
            if req.timing == "beginning":
                actual_w = min(balance, withdrawal)
                balance = (balance - actual_w) * (ONE + monthly_rate)
            else:
                balance = balance * (ONE + monthly_rate)
                actual_w = min(balance, withdrawal)
                balance = balance - actual_w

            total_withdrawn += actual_w
            yr_withdrawn += actual_w
            if balance <= ZERO:
                balance = ZERO
                if depleted_month is None:
                    depleted_month = m

        if m % 12 == 0:
            yearly_breakdown.append(
                {
                    "year": m // 12,
                    "annual_withdrawn": money_float(yr_withdrawn),
                    "cumulative_withdrawn": money_float(total_withdrawn),
                    "ending_balance": money_float(balance),
                }
            )
            yr_withdrawn = ZERO

    return {
        "initial_corpus": money_float(corpus),
        "monthly_withdrawal": money_float(withdrawal),
        "total_withdrawn": money_float(total_withdrawn),
        "final_balance": money_float(balance),
        "is_depleted": depleted_month is not None,
        "depleted_month": depleted_month,
        "months_sustained": depleted_month if depleted_month is not None else total_months,
        "yearly_breakdown": yearly_breakdown,
        "assumptions": [
            f"Withdrawals occur at the {req.timing} of each month.",
            "Withdrawals stop automatically once the corpus depletes to ₹0.00.",
        ],
        "formula": "Month-by-month simulation: Balance_t = Balance_{t-1} * (1 + r_m) - Withdrawal.",
        "chart_data": {
            "labels": [f"Year {row['year']}" for row in yearly_breakdown],
            "ending_balance": [row["ending_balance"] for row in yearly_breakdown],
            "cumulative_withdrawn": [row["cumulative_withdrawn"] for row in yearly_breakdown],
        },
    }


def calculate_compound_interest(req: CompoundInterestCalcRequest) -> Dict[str, Any]:
    """Calculate compound interest supporting custom compounding frequencies and fractional years."""
    p = to_decimal(req.principal)
    r = to_decimal(req.annual_rate) / HUNDRED
    n = Decimal(req.compounding_per_year)
    t = to_decimal(req.years)

    if r == ZERO:
        amount = p
    else:
        periods = float(n * t)
        factor = Decimal(str(float(ONE + r / n) ** periods))
        amount = p * factor

    amount_r = round_money(amount)
    interest_r = round_money(amount_r - p)

    whole_years = max(1, int(req.years))
    yearly_breakdown = []
    for y in range(1, whole_years + 1):
        val_y = round_money(p * Decimal(str(float(ONE + r / n) ** float(n * Decimal(y)))))
        yearly_breakdown.append(
            {
                "year": y,
                "principal": money_float(p),
                "interest_earned": money_float(val_y - p),
                "total_amount": money_float(val_y),
            }
        )

    return {
        "principal": money_float(p),
        "total_interest": money_float(interest_r),
        "total_amount": money_float(amount_r),
        "effective_annual_rate": float(
            round_rate(((Decimal(str(float(ONE + r / n) ** req.compounding_per_year)) - ONE) * HUNDRED))
        ),
        "compounding_per_year": req.compounding_per_year,
        "yearly_breakdown": yearly_breakdown,
        "assumptions": [f"Compounded {req.compounding_per_year} times per year."],
        "formula": "A = P * (1 + r / n)^(n * t); CI = A - P",
        "chart_data": {
            "composition": {"labels": ["Principal", "Compound Interest"], "values": [money_float(p), money_float(interest_r)]},
            "yearly": {
                "labels": [f"Year {row['year']}" for row in yearly_breakdown],
                "total_amount": [row["total_amount"] for row in yearly_breakdown],
            },
        },
    }


def calculate_cagr(req: CAGRCalcRequest) -> Dict[str, Any]:
    """Calculate Compound Annual Growth Rate including zero and negative growth."""
    v0 = to_decimal(req.beginning_value)
    v1 = to_decimal(req.ending_value)
    t = float(req.years)
    if v1 == ZERO:
        cagr_pct = Decimal("-100.00")
    else:
        ratio = float(v1 / v0)
        cagr_pct = round_rate(Decimal(str((ratio ** (1.0 / t) - 1.0) * 100.0)))

    abs_return = round_rate(((v1 - v0) / v0) * HUNDRED)
    return {
        "beginning_value": money_float(v0),
        "ending_value": money_float(v1),
        "years": req.years,
        "cagr_percent": float(cagr_pct),
        "absolute_return_percent": float(abs_return),
        "total_gain_or_loss": money_float(v1 - v0),
        "assumptions": ["CAGR smooths volatility into a constant annual compounding rate."],
        "formula": "CAGR = ((Ending Value / Beginning Value)^(1 / Years) - 1) * 100",
        "chart_data": {
            "labels": ["Beginning Value", "Ending Value"],
            "values": [money_float(v0), money_float(v1)],
        },
    }


def calculate_roi(req: ROICalcRequest) -> Dict[str, Any]:
    """Calculate absolute ROI and optional annualized ROI."""
    inv = to_decimal(req.invested_amount)
    ret = to_decimal(req.returned_amount)
    net_gain = round_money(ret - inv)
    roi_pct = round_rate((net_gain / inv) * HUNDRED)

    annualized_roi = None
    if req.years is not None and req.years > 0:
        if ret == ZERO:
            annualized_roi = -100.0
        else:
            annualized_roi = float(
                round_rate(Decimal(str(((float(ret / inv) ** (1.0 / req.years)) - 1.0) * 100.0)))
            )

    return {
        "invested_amount": money_float(inv),
        "returned_amount": money_float(ret),
        "net_gain": money_float(net_gain),
        "roi_percent": float(roi_pct),
        "annualized_roi_percent": annualized_roi,
        "assumptions": ["Does not subtract taxes, brokerage, or inflation unless manually deducted."],
        "formula": "ROI (%) = ((Returned Amount - Invested Amount) / Invested Amount) * 100",
        "chart_data": {
            "labels": ["Invested", "Returned"],
            "values": [money_float(inv), money_float(ret)],
        },
    }


def calculate_dividend_income(req: DividendIncomeCalcRequest) -> Dict[str, Any]:
    """Calculate projected annual and periodic dividend income with dividend growth."""
    inv = to_decimal(req.investment_amount)
    y_pct = to_decimal(req.dividend_yield_percent) / HUNDRED
    g_pct = to_decimal(req.annual_dividend_growth) / HUNDRED
    div_map = {"annual": ONE, "quarterly": Decimal("4"), "monthly": TWELVE}
    divisor = div_map[req.payout_frequency]

    yearly_breakdown = []
    total_dividends = ZERO
    current_annual = inv * y_pct
    for y in range(1, req.years + 1):
        if y > 1:
            current_annual = current_annual * (ONE + g_pct)
        total_dividends += current_annual
        yearly_breakdown.append(
            {
                "year": y,
                "annual_dividend": money_float(current_annual),
                "per_payout": money_float(current_annual / divisor),
                "cumulative_dividend": money_float(total_dividends),
            }
        )

    yr1 = inv * y_pct
    return {
        "investment_amount": money_float(inv),
        "year1_annual_dividend": money_float(yr1),
        "year1_monthly_equivalent": money_float(yr1 / TWELVE),
        "year1_per_payout": money_float(yr1 / divisor),
        "total_projected_dividends": money_float(total_dividends),
        "payout_frequency": req.payout_frequency,
        "yearly_breakdown": yearly_breakdown,
        "assumptions": ["Dividends are not guaranteed and are taxable in India at slab rates in the hands of shareholders."],
        "formula": "Annual Dividend_t = Investment * Yield * (1 + Growth)^(t - 1)",
        "chart_data": {
            "labels": [f"Year {row['year']}" for row in yearly_breakdown],
            "annual_dividend": [row["annual_dividend"] for row in yearly_breakdown],
            "cumulative_dividend": [row["cumulative_dividend"] for row in yearly_breakdown],
        },
    }


# ---------------------------------------------------------------------------
# BANKING & BORROWING CALCULATORS
# ---------------------------------------------------------------------------

def calculate_home_loan(req: HomeLoanCalcRequest) -> Dict[str, Any]:
    """Calculate home loan EMI, down payment, processing fee, and amortization."""
    principal = to_decimal(req.property_value) - to_decimal(req.down_payment)
    months = req.years * 12
    emi = round_money(_compute_emi_decimal(principal, to_decimal(req.annual_rate), months))
    total_interest, monthly_rows, yearly_rows = _amortization_schedule(principal, to_decimal(req.annual_rate), months)
    processing_fee = round_money(principal * to_decimal(req.processing_fee_percent) / HUNDRED)

    return {
        "property_value": money_float(req.property_value),
        "down_payment": money_float(req.down_payment),
        "loan_amount": money_float(principal),
        "monthly_emi": money_float(emi),
        "total_interest": money_float(total_interest),
        "processing_fee": money_float(processing_fee),
        "total_payment": money_float(principal + total_interest + processing_fee),
        "months": months,
        "yearly_breakdown": yearly_rows,
        "monthly_schedule": monthly_rows,
        "assumptions": ["Floating rate changes and stamp duty/registration charges are excluded."],
        "formula": "Loan = Property Value - Down Payment; EMI = P * r * (1 + r)^n / ((1 + r)^n - 1)",
        "chart_data": {
            "composition": {
                "labels": ["Principal Loan", "Total Interest", "Processing Fee"],
                "values": [money_float(principal), money_float(total_interest), money_float(processing_fee)],
            },
            "yearly": {
                "labels": [f"Year {row['year']}" for row in yearly_rows],
                "principal_paid": [row["principal_paid"] for row in yearly_rows],
                "interest_paid": [row["interest_paid"] for row in yearly_rows],
            },
        },
    }


def calculate_car_loan(req: CarLoanCalcRequest) -> Dict[str, Any]:
    """Calculate car loan EMI and total cost."""
    principal = to_decimal(req.vehicle_price) - to_decimal(req.down_payment)
    months = req.years * 12
    emi = round_money(_compute_emi_decimal(principal, to_decimal(req.annual_rate), months))
    total_interest, monthly_rows, yearly_rows = _amortization_schedule(principal, to_decimal(req.annual_rate), months)

    return {
        "vehicle_price": money_float(req.vehicle_price),
        "down_payment": money_float(req.down_payment),
        "loan_amount": money_float(principal),
        "monthly_emi": money_float(emi),
        "total_interest": money_float(total_interest),
        "total_loan_payment": money_float(principal + total_interest),
        "total_outflow_with_down_payment": money_float(to_decimal(req.vehicle_price) + total_interest),
        "yearly_breakdown": yearly_rows,
        "monthly_schedule": monthly_rows,
        "assumptions": ["Excludes insurance, road tax, and dealer accessories unless included in vehicle price."],
        "formula": "EMI = (Vehicle Price - Down Payment) * r * (1 + r)^n / ((1 + r)^n - 1)",
        "chart_data": {
            "composition": {
                "labels": ["Down Payment", "Loan Principal", "Total Interest"],
                "values": [money_float(req.down_payment), money_float(principal), money_float(total_interest)],
            }
        },
    }


def calculate_education_loan(req: EducationLoanCalcRequest) -> Dict[str, Any]:
    """Calculate education loan with moratorium simple/compound interest accrual."""
    p = to_decimal(req.principal)
    r_annual = to_decimal(req.annual_rate) / HUNDRED
    r_month = r_annual / TWELVE

    if req.moratorium_months > 0:
        if req.simple_interest_during_moratorium:
            moratorium_interest = p * r_month * Decimal(req.moratorium_months)
        else:
            moratorium_interest = p * (dec_pow(ONE + r_month, req.moratorium_months) - ONE)
    else:
        moratorium_interest = ZERO

    capitalized_principal = round_money(p + moratorium_interest)
    rep_months = req.repayment_years * 12
    emi = round_money(_compute_emi_decimal(capitalized_principal, to_decimal(req.annual_rate), rep_months))
    rep_interest, monthly_rows, yearly_rows = _amortization_schedule(
        capitalized_principal, to_decimal(req.annual_rate), rep_months
    )
    total_interest = round_money(moratorium_interest + rep_interest)

    return {
        "sanctioned_principal": money_float(p),
        "moratorium_months": req.moratorium_months,
        "moratorium_interest": money_float(moratorium_interest),
        "capitalized_principal": money_float(capitalized_principal),
        "monthly_emi": money_float(emi),
        "repayment_interest": money_float(rep_interest),
        "total_interest": money_float(total_interest),
        "total_repayment": money_float(p + total_interest),
        "yearly_breakdown": yearly_rows,
        "monthly_schedule": monthly_rows,
        "assumptions": [
            "Indian banks typically charge simple interest during the study + grace moratorium period.",
            "Unpaid moratorium interest capitalizes into the repayment principal.",
        ],
        "formula": "Moratorium SI = P * (r/12) * m_moratorium; EMI calculated on (P + Moratorium Interest).",
        "chart_data": {
            "composition": {
                "labels": ["Principal", "Moratorium Interest", "Repayment Interest"],
                "values": [money_float(p), money_float(moratorium_interest), money_float(rep_interest)],
            }
        },
    }


def calculate_prepayment(req: PrepaymentCalcRequest) -> Dict[str, Any]:
    """Calculate interest and tenure saved via extra monthly EMI and/or lump-sum prepayment."""
    p = to_decimal(req.principal)
    r_annual = to_decimal(req.annual_rate)
    r_month = r_annual / (TWELVE * HUNDRED)
    orig_emi = _compute_emi_decimal(p, r_annual, req.months)
    orig_interest, _, orig_yearly = _amortization_schedule(p, r_annual, req.months)

    extra_emi = to_decimal(req.extra_monthly_emi)
    lump = to_decimal(req.lump_sum_prepayment)

    balance = p
    new_interest = ZERO
    months_taken = 0
    yearly_comparison = []
    yr_interest = ZERO
    yr_principal = ZERO

    for m in range(1, req.months + 1):
        if balance <= ZERO:
            break
        months_taken += 1
        interest_comp = balance * r_month
        new_interest += interest_comp
        yr_interest += interest_comp

        scheduled_payment = orig_emi + extra_emi
        principal_comp = max(ZERO, scheduled_payment - interest_comp)
        if principal_comp >= balance:
            principal_comp = balance
            balance = ZERO
        else:
            balance -= principal_comp

        if m == req.prepayment_at_month and lump > ZERO and balance > ZERO:
            lump_applied = min(balance, lump)
            balance -= lump_applied
            principal_comp += lump_applied

        yr_principal += principal_comp

        if m % 12 == 0 or balance == ZERO:
            yearly_comparison.append(
                {
                    "year": (m - 1) // 12 + 1,
                    "principal_paid": money_float(yr_principal),
                    "interest_paid": money_float(yr_interest),
                    "ending_balance": money_float(balance),
                }
            )
            yr_principal = ZERO
            yr_interest = ZERO

    interest_saved = round_money(orig_interest - new_interest)
    months_saved = req.months - months_taken

    return {
        "original_emi": money_float(orig_emi),
        "new_monthly_outflow": money_float(orig_emi + extra_emi),
        "original_months": req.months,
        "new_months": months_taken,
        "months_saved": months_saved,
        "original_total_interest": money_float(orig_interest),
        "new_total_interest": money_float(new_interest),
        "interest_saved": money_float(interest_saved),
        "yearly_breakdown": yearly_comparison,
        "original_yearly_breakdown": orig_yearly,
        "assumptions": [
            "Assumes EMI stays constant and prepayments reduce loan tenure rather than EMI.",
            "Assumes zero prepayment penalty (floating-rate individual loans in India have zero foreclosure charges per RBI rules).",
        ],
        "formula": "Monthly reducing balance: Balance_t = Balance_{t-1} * (1 + r) - (EMI + Extra_EMI) - LumpSum_t",
        "chart_data": {
            "labels": ["Original Interest", "With Prepayment Interest", "Interest Saved"],
            "values": [money_float(orig_interest), money_float(new_interest), money_float(interest_saved)],
        },
    }


def calculate_fixed_deposit(req: FixedDepositCalcRequest) -> Dict[str, Any]:
    """Calculate Fixed Deposit maturity value and interest (cumulative or periodic payout)."""
    p = to_decimal(req.principal)
    r = to_decimal(req.annual_rate) / HUNDRED
    t = to_decimal(req.years)
    freq_map = {"quarterly": 4, "monthly": 12, "annual": 1}
    n = freq_map[req.compounding]

    if req.payout_mode == "non_cumulative":
        total_interest = round_money(p * r * t)
        maturity_amount = p
        periodic_payout = round_money((p * r) / Decimal(n))
    else:
        if r == ZERO:
            maturity_amount = p
        else:
            maturity_amount = round_money(p * Decimal(str(float(ONE + r / Decimal(n)) ** float(Decimal(n) * t))))
        total_interest = round_money(maturity_amount - p)
        periodic_payout = ZERO

    whole_years = max(1, int(req.years))
    yearly_breakdown = []
    for y in range(1, whole_years + 1):
        if req.payout_mode == "non_cumulative":
            val = p + round_money(p * r * Decimal(y))
        else:
            val = round_money(p * Decimal(str(float(ONE + r / Decimal(n)) ** (n * y))))
        yearly_breakdown.append(
            {
                "year": y,
                "principal": money_float(p),
                "interest_accrued": money_float(val - p),
                "total_value": money_float(val),
            }
        )

    return {
        "principal": money_float(p),
        "maturity_amount": money_float(maturity_amount),
        "total_interest": money_float(total_interest),
        "periodic_payout": money_float(periodic_payout),
        "compounding": req.compounding,
        "payout_mode": req.payout_mode,
        "yearly_breakdown": yearly_breakdown,
        "assumptions": [
            "Indian bank FDs generally compound quarterly unless opted for monthly/quarterly interest payout.",
            "FD interest is taxable under Income from Other Sources; TDS applies above statutory thresholds.",
        ],
        "formula": "Cumulative: A = P * (1 + r / n)^(n * t); Non-cumulative payout = (P * r) / n.",
        "chart_data": {
            "composition": {"labels": ["Principal", "Total Interest"], "values": [money_float(p), money_float(total_interest)]}
        },
    }


def calculate_recurring_deposit(req: RecurringDepositCalcRequest) -> Dict[str, Any]:
    """Calculate Indian bank Recurring Deposit with quarterly compounding."""
    p = to_decimal(req.monthly_deposit)
    r = to_decimal(req.annual_rate) / HUNDRED
    n_months = req.months
    quarterly_rate = r / Decimal("4")

    maturity = ZERO
    for k in range(1, n_months + 1):
        months_remaining = n_months - k + 1
        quarters = float(months_remaining) / 3.0
        if r == ZERO:
            maturity += p
        else:
            maturity += p * Decimal(str(float(ONE + quarterly_rate) ** quarters))

    maturity_r = round_money(maturity)
    total_deposited = round_money(p * Decimal(n_months))
    total_interest = round_money(maturity_r - total_deposited)

    return {
        "monthly_deposit": money_float(p),
        "months": n_months,
        "total_deposited": money_float(total_deposited),
        "total_interest": money_float(total_interest),
        "maturity_amount": money_float(maturity_r),
        "assumptions": [
            "Follows Indian bank quarterly compounding convention for Recurring Deposits.",
            "Each monthly installment earns interest for its remaining quarters.",
        ],
        "formula": "M = sum_{k=1..n} P * (1 + r / 4)^((n - k + 1) / 3)",
        "chart_data": {
            "composition": {
                "labels": ["Total Deposited", "Interest Earned"],
                "values": [money_float(total_deposited), money_float(total_interest)],
            }
        },
    }


def calculate_credit_card_interest(req: CreditCardInterestCalcRequest) -> Dict[str, Any]:
    """Simulate revolving credit card balance payoff and warn on debt traps."""
    bal = to_decimal(req.outstanding_balance)
    r_m = to_decimal(req.monthly_interest_rate) / HUNDRED
    pmt = to_decimal(req.monthly_payment)

    first_interest = bal * r_m
    if pmt <= first_interest and r_m > ZERO:
        return {
            "outstanding_balance": money_float(bal),
            "monthly_interest_rate": float(round_rate(req.monthly_interest_rate)),
            "effective_apr": float(round_rate(((dec_pow(ONE + r_m, 12) - ONE) * HUNDRED))),
            "monthly_payment": money_float(pmt),
            "first_month_interest": money_float(first_interest),
            "is_debt_trap": True,
            "months_to_payoff": None,
            "total_interest_paid": None,
            "total_paid": None,
            "warning": "Monthly payment does not exceed first-month interest; balance will grow indefinitely.",
            "assumptions": ["No new card purchases assumed; excludes GST (18%) on credit card interest."],
            "formula": "Balance_t = Balance_{t-1} * (1 + r_m) - Monthly Payment",
            "chart_data": {"labels": ["First Month Interest", "Your Monthly Payment"], "values": [money_float(first_interest), money_float(pmt)]},
        }

    total_interest = ZERO
    total_paid = ZERO
    months = 0
    schedule = []
    cur = bal
    while cur > ZERO and months < 600:
        months += 1
        interest = cur * r_m
        total_interest += interest
        cur_with_int = cur + interest
        actual_pmt = min(cur_with_int, pmt)
        cur = cur_with_int - actual_pmt
        total_paid += actual_pmt
        if months <= 36:
            schedule.append(
                {
                    "month": months,
                    "interest_charged": money_float(interest),
                    "payment": money_float(actual_pmt),
                    "ending_balance": money_float(cur),
                }
            )

    return {
        "outstanding_balance": money_float(bal),
        "monthly_interest_rate": float(round_rate(req.monthly_interest_rate)),
        "effective_apr": float(round_rate(((dec_pow(ONE + r_m, 12) - ONE) * HUNDRED))),
        "monthly_payment": money_float(pmt),
        "first_month_interest": money_float(first_interest),
        "is_debt_trap": False,
        "months_to_payoff": months,
        "total_interest_paid": money_float(total_interest),
        "total_paid": money_float(total_paid),
        "monthly_schedule": schedule,
        "assumptions": ["Assumes zero fresh card spends during payoff; 18% GST on finance charges not added."],
        "formula": "Effective APR = ((1 + r_m)^12 - 1) * 100; Balance_t = Balance_{t-1} * (1 + r_m) - Payment",
        "chart_data": {
            "composition": {
                "labels": ["Original Balance", "Total Interest Paid"],
                "values": [money_float(bal), money_float(total_interest)],
            }
        },
    }


# ---------------------------------------------------------------------------
# PERSONAL FINANCE CALCULATORS
# ---------------------------------------------------------------------------

def calculate_emergency_fund(req: EmergencyFundCalcRequest) -> Dict[str, Any]:
    """Calculate emergency fund target, shortfall/surplus, and months to build."""
    monthly_need = to_decimal(req.monthly_essential_expenses) + to_decimal(req.monthly_emi)
    target = round_money(monthly_need * Decimal(req.months_coverage))
    current = to_decimal(req.current_emergency_savings)
    shortfall = round_money(max(ZERO, target - current))
    surplus = round_money(max(ZERO, current - target))
    contrib = to_decimal(req.monthly_contribution)

    months_to_target: Optional[int] = None
    if shortfall == ZERO:
        months_to_target = 0
    elif contrib > ZERO:
        months_to_target = int((shortfall / contrib).to_integral_value(rounding="ROUND_CEILING"))

    current_runway = float(round_rate(current / monthly_need)) if monthly_need > ZERO else None

    return {
        "monthly_essential_outflow": money_float(monthly_need),
        "target_emergency_fund": money_float(target),
        "current_emergency_savings": money_float(current),
        "shortfall": money_float(shortfall),
        "surplus": money_float(surplus),
        "current_runway_months": current_runway,
        "months_to_target": months_to_target,
        "assumptions": ["Emergency fund should stay in liquid assets (savings, sweep-in FD, or liquid funds)."],
        "formula": "Target Fund = (Essential Expenses + Monthly EMI) * Coverage Months",
        "chart_data": {
            "labels": ["Current Savings", "Remaining Shortfall", "Target Fund"],
            "values": [money_float(current), money_float(shortfall), money_float(target)],
        },
    }


def calculate_retirement(req: RetirementCalcRequest) -> Dict[str, Any]:
    """Calculate retirement corpus and required monthly SIP."""
    years_to_retire = req.retirement_age - req.current_age
    years_in_retirement = req.life_expectancy - req.retirement_age
    inf = to_decimal(req.inflation_rate) / HUNDRED
    pre_r = to_decimal(req.pre_retirement_return) / HUNDRED
    post_r = to_decimal(req.post_retirement_return) / HUNDRED

    expense_at_ret = to_decimal(req.current_monthly_expenses) * dec_pow(ONE + inf, years_to_retire)
    annual_exp_ret = expense_at_ret * TWELVE

    # Real annual return in retirement
    real_r = ((ONE + post_r) / (ONE + inf)) - ONE
    if abs(real_r) < Decimal("0.000001"):
        required_corpus = annual_exp_ret * Decimal(years_in_retirement)
    else:
        required_corpus = annual_exp_ret * ((ONE - dec_pow(ONE + real_r, -years_in_retirement)) / real_r) * (ONE + real_r)

    existing_fv = to_decimal(req.current_savings) * dec_pow(ONE + pre_r, years_to_retire)
    corpus_gap = max(ZERO, required_corpus - existing_fv)

    months_to_ret = years_to_retire * 12
    m_rate = pre_r / TWELVE
    if corpus_gap == ZERO:
        required_sip = ZERO
    elif m_rate == ZERO:
        required_sip = corpus_gap / Decimal(months_to_ret)
    else:
        factor = (dec_pow(ONE + m_rate, months_to_ret) - ONE) / m_rate
        required_sip = corpus_gap / factor

    return {
        "years_to_retirement": years_to_retire,
        "years_in_retirement": years_in_retirement,
        "monthly_expense_at_retirement": money_float(expense_at_ret),
        "required_retirement_corpus": money_float(required_corpus),
        "existing_savings_future_value": money_float(existing_fv),
        "corpus_gap": money_float(corpus_gap),
        "required_monthly_sip": money_float(required_sip),
        "assumptions": [
            "Uses inflation-adjusted annuity due during retirement years.",
            "Assumes pre-retirement SIP contributions at end of each month.",
        ],
        "formula": "Corpus = PV of inflation-indexed retirement expenses using real return ((1+r_post)/(1+i) - 1).",
        "chart_data": {
            "labels": ["Existing Savings FV", "Corpus Gap", "Total Required Corpus"],
            "values": [money_float(existing_fv), money_float(corpus_gap), money_float(required_corpus)],
        },
    }


def calculate_financial_goals(req: FinancialGoalsCalcRequest) -> Dict[str, Any]:
    """Calculate inflation-adjusted goal target and monthly SIP needed."""
    cost_now = to_decimal(req.current_goal_cost)
    inf = to_decimal(req.inflation_rate) / HUNDRED
    ret = to_decimal(req.expected_return) / HUNDRED
    existing = to_decimal(req.existing_savings)

    future_cost = round_money(cost_now * dec_pow(ONE + inf, req.years))
    existing_fv = round_money(existing * dec_pow(ONE + ret, req.years))
    gap = round_money(max(ZERO, future_cost - existing_fv))

    months = req.years * 12
    m_rate = ret / TWELVE
    if gap == ZERO:
        req_sip = ZERO
    elif m_rate == ZERO:
        req_sip = gap / Decimal(months)
    else:
        req_sip = gap / ((dec_pow(ONE + m_rate, months) - ONE) / m_rate)

    return {
        "goal_name": req.goal_name,
        "current_goal_cost": money_float(cost_now),
        "inflation_adjusted_target": money_float(future_cost),
        "existing_savings_future_value": money_float(existing_fv),
        "shortfall_to_fund": money_float(gap),
        "required_monthly_sip": money_float(req_sip),
        "assumptions": ["End-of-month SIP contribution assumed."],
        "formula": "Target = Current Cost * (1 + i)^t; SIP = Gap / [((1 + r_m)^n - 1) / r_m]",
        "chart_data": {
            "labels": ["Current Cost", "Inflation Impact", "Target Corpus"],
            "values": [money_float(cost_now), money_float(future_cost - cost_now), money_float(future_cost)],
        },
    }


def calculate_net_worth(req: NetWorthCalcRequest) -> Dict[str, Any]:
    """Calculate total assets, total liabilities, net worth, and debt-to-asset ratio."""
    assets = to_decimal(req.liquid_assets) + to_decimal(req.investments) + to_decimal(req.property_and_other_assets)
    liabilities = to_decimal(req.home_and_other_loans) + to_decimal(req.credit_card_and_short_debt)
    net_worth = round_money(assets - liabilities)
    debt_ratio = float(round_rate((liabilities / assets) * HUNDRED)) if assets > ZERO else 0.0

    return {
        "total_assets": money_float(assets),
        "total_liabilities": money_float(liabilities),
        "net_worth": money_float(net_worth),
        "debt_to_asset_ratio_percent": debt_ratio,
        "assumptions": ["Assets and liabilities reflect user-entered market/outstanding values."],
        "formula": "Net Worth = Total Assets - Total Liabilities",
        "chart_data": {
            "labels": ["Liquid Assets", "Investments", "Property/Other", "Loans", "Short Debt"],
            "values": [
                money_float(req.liquid_assets),
                money_float(req.investments),
                money_float(req.property_and_other_assets),
                money_float(req.home_and_other_loans),
                money_float(req.credit_card_and_short_debt),
            ],
        },
    }


def calculate_salary_allocation(req: SalaryAllocationCalcRequest) -> Dict[str, Any]:
    """Allocate net monthly salary across Needs, Wants, and Savings/Investments."""
    income = to_decimal(req.monthly_net_income)
    needs = round_money(income * to_decimal(req.needs_percent) / HUNDRED)
    wants = round_money(income * to_decimal(req.wants_percent) / HUNDRED)
    savings = round_money(income - needs - wants)

    return {
        "monthly_net_income": money_float(income),
        "needs_monthly": money_float(needs),
        "wants_monthly": money_float(wants),
        "savings_monthly": money_float(savings),
        "annual_savings": money_float(savings * TWELVE),
        "assumptions": ["Default 50/30/20 rule can be customized as long as weights sum to 100%."],
        "formula": "Allocation = Monthly Net Income * (Category % / 100)",
        "chart_data": {
            "labels": ["Needs", "Wants", "Savings & Investments"],
            "values": [money_float(needs), money_float(wants), money_float(savings)],
        },
    }


# ---------------------------------------------------------------------------
# RULE-DEPENDENT INDIAN STATUTORY TOOLS (INCOME TAX, EPF, TAKE-HOME SALARY)
# ---------------------------------------------------------------------------

SUPPORTED_TAX_RULES = {
    "2025-26": {
        "reference": "Finance Act, 2025 (Union Budget 2025-26), Section 115BAC(1A) & Income-tax Act, 1961",
        "effective_from": "2025-04-01",
        "new_standard_deduction": Decimal("75000"),
        "old_standard_deduction": Decimal("50000"),
        "new_slabs": [
            (Decimal("400000"), Decimal("0.00")),
            (Decimal("800000"), Decimal("0.05")),
            (Decimal("1200000"), Decimal("0.10")),
            (Decimal("1600000"), Decimal("0.15")),
            (Decimal("2000000"), Decimal("0.20")),
            (Decimal("2400000"), Decimal("0.25")),
            (None, Decimal("0.30")),
        ],
        "new_87a_limit": Decimal("1200000"),
    },
    "2024-25": {
        "reference": "Finance (No. 2) Act, 2024, Section 115BAC(1A) & Income-tax Act, 1961",
        "effective_from": "2024-04-01",
        "new_standard_deduction": Decimal("75000"),
        "old_standard_deduction": Decimal("50000"),
        "new_slabs": [
            (Decimal("300000"), Decimal("0.00")),
            (Decimal("700000"), Decimal("0.05")),
            (Decimal("1000000"), Decimal("0.10")),
            (Decimal("1200000"), Decimal("0.15")),
            (Decimal("1500000"), Decimal("0.20")),
            (None, Decimal("0.30")),
        ],
        "new_87a_limit": Decimal("700000"),
    },
}

SUPPORTED_EPF_RULES = {
    "2024-25": {
        "rate": Decimal("8.25"),
        "reference": "EPFO Notified Interest Rate for FY 2024-25 (8.25% p.a.), EPS wage ceiling ₹15,000/month",
        "effective_from": "2024-04-01",
    },
    "2025-26": {
        "rate": Decimal("8.25"),
        "reference": "EPFO Provisional Baseline 8.25% p.a. (subject to Ministry of Finance notification for FY 2025-26)",
        "effective_from": "2025-04-01",
    },
}


def _compute_slab_tax(taxable_income: Decimal, slabs: List[Tuple[Optional[Decimal], Decimal]]) -> Tuple[Decimal, List[Dict[str, Any]]]:
    """Compute progressive slab tax and detailed slab breakdown."""
    prev_limit = ZERO
    total_tax = ZERO
    breakdown: List[Dict[str, Any]] = []
    for upper, rate in slabs:
        if taxable_income <= prev_limit:
            tax_in_slab = ZERO
            taxable_in_slab = ZERO
        elif upper is None:
            taxable_in_slab = taxable_income - prev_limit
            tax_in_slab = taxable_in_slab * rate
        else:
            taxable_in_slab = min(taxable_income, upper) - prev_limit
            tax_in_slab = taxable_in_slab * rate
        total_tax += tax_in_slab
        breakdown.append(
            {
                "slab": f"₹{int(prev_limit):,} - " + (f"₹{int(upper):,}" if upper else "Above"),
                "rate_percent": float(rate * HUNDRED),
                "taxable_in_slab": money_float(taxable_in_slab),
                "tax": money_float(tax_in_slab),
            }
        )
        if upper is not None:
            prev_limit = upper
    return total_tax, breakdown


def _compute_surcharge(tax_after_rebate: Decimal, taxable_income: Decimal, regime: str) -> Decimal:
    """Compute statutory surcharge rates for individual resident taxpayers."""
    if taxable_income <= Decimal("5000000"):
        return ZERO
    if taxable_income <= Decimal("10000000"):
        rate = Decimal("0.10")
    elif taxable_income <= Decimal("20000000"):
        rate = Decimal("0.15")
    elif taxable_income <= Decimal("50000000"):
        rate = Decimal("0.25")
    else:
        rate = Decimal("0.25") if regime == "new" else Decimal("0.37")
    return tax_after_rebate * rate


def calculate_income_tax(req: IncomeTaxCalcRequest) -> Dict[str, Any]:
    """Calculate Indian Income Tax using verified official FY rules."""
    if req.financial_year not in SUPPORTED_TAX_RULES:
        raise RuleUnavailableError(
            "Income Tax Calculator",
            req.financial_year,
            "Verified official income tax slabs, standard deduction, and Section 87A rebate limits are only loaded for FY 2024-25 and FY 2025-26.",
        )

    rule = SUPPORTED_TAX_RULES[req.financial_year]
    gross = to_decimal(req.annual_gross_income)

    if req.regime == "new":
        std_ded = rule["new_standard_deduction"] if req.is_salaried else ZERO
        other_ded = ZERO
        taxable = max(ZERO, gross - std_ded)
        slabs = rule["new_slabs"]
        slab_tax, slab_rows = _compute_slab_tax(taxable, slabs)
        limit_87a = rule["new_87a_limit"]
        if taxable <= limit_87a:
            rebate_87a = slab_tax
        else:
            # Marginal relief: tax before cess cannot exceed taxable income over 87A limit
            excess_income = taxable - limit_87a
            rebate_87a = max(ZERO, slab_tax - excess_income)
        tax_after_rebate = max(ZERO, slab_tax - rebate_87a)
    else:
        std_ded = rule["old_standard_deduction"] if req.is_salaried else ZERO
        ded_80c = min(to_decimal(req.deduction_80c), Decimal("150000"))
        ded_80d = min(to_decimal(req.deduction_80d), Decimal("100000"))
        ded_nps = min(to_decimal(req.nps_80ccd_1b), Decimal("50000"))
        hra = to_decimal(req.hra_exemption)
        other_ded = ded_80c + ded_80d + ded_nps + hra
        taxable = max(ZERO, gross - std_ded - other_ded)

        if req.age_category == "super_senior_80_plus":
            slabs = [
                (Decimal("500000"), Decimal("0.00")),
                (Decimal("1000000"), Decimal("0.20")),
                (None, Decimal("0.30")),
            ]
        elif req.age_category == "senior_60_80":
            slabs = [
                (Decimal("300000"), Decimal("0.00")),
                (Decimal("500000"), Decimal("0.05")),
                (Decimal("1000000"), Decimal("0.20")),
                (None, Decimal("0.30")),
            ]
        else:
            slabs = [
                (Decimal("250000"), Decimal("0.00")),
                (Decimal("500000"), Decimal("0.05")),
                (Decimal("1000000"), Decimal("0.20")),
                (None, Decimal("0.30")),
            ]
        slab_tax, slab_rows = _compute_slab_tax(taxable, slabs)
        rebate_87a = min(slab_tax, Decimal("12500")) if taxable <= Decimal("500000") else ZERO
        tax_after_rebate = max(ZERO, slab_tax - rebate_87a)

    surcharge = _compute_surcharge(tax_after_rebate, taxable, req.regime)
    cess = (tax_after_rebate + surcharge) * Decimal("0.04")
    total_tax = round_money(tax_after_rebate + surcharge + cess)
    effective_rate = float(round_rate((total_tax / gross) * HUNDRED)) if gross > ZERO else 0.0

    return {
        "financial_year": req.financial_year,
        "regime": req.regime,
        "rule_reference": rule["reference"],
        "effective_from": rule["effective_from"],
        "annual_gross_income": money_float(gross),
        "standard_deduction": money_float(min(gross, std_ded)),
        "chapter_via_and_hra_deductions": money_float(other_ded),
        "taxable_income": money_float(taxable),
        "slab_tax": money_float(slab_tax),
        "rebate_87a": money_float(rebate_87a),
        "surcharge": money_float(surcharge),
        "health_and_education_cess": money_float(cess),
        "total_tax_payable": money_float(total_tax),
        "effective_tax_rate_percent": effective_rate,
        "post_tax_income": money_float(gross - total_tax),
        "slab_breakdown": slab_rows,
        "assumptions": [
            f"Rule source: {rule['reference']} (effective {rule['effective_from']}).",
            "Assumes resident individual with normal slab-rate salary/business income (excludes special-rate capital gains).",
            "Includes 4% Health & Education Cess and Section 87A rebate with marginal relief where applicable.",
        ],
        "formula": "Total Tax = (Slab Tax - Sec 87A Rebate + Surcharge) * 1.04",
        "chart_data": {
            "composition": {
                "labels": ["Post-Tax Income", "Income Tax & Cess"],
                "values": [money_float(gross - total_tax), money_float(total_tax)],
            }
        },
    }


def calculate_epf(req: EPFCalcRequest) -> Dict[str, Any]:
    """Calculate EPF corpus with EPS wage ceiling and official EPFO notified rate."""
    if req.financial_year not in SUPPORTED_EPF_RULES:
        raise RuleUnavailableError(
            "EPF Calculator",
            req.financial_year,
            "Verified EPFO interest rate and EPS wage ceiling rules are only loaded for FY 2024-25 and FY 2025-26.",
        )

    rule = SUPPORTED_EPF_RULES[req.financial_year]
    rate_annual = rule["rate"] / HUNDRED
    m_rate = rate_annual / TWELVE

    basic = to_decimal(req.monthly_basic_da)
    growth = to_decimal(req.annual_salary_growth) / HUNDRED
    emp_pct = to_decimal(req.employee_percent) / HUNDRED
    empr_pct = to_decimal(req.employer_percent) / HUNDRED
    balance = to_decimal(req.current_epf_balance)

    total_emp_contrib = ZERO
    total_empr_epf_contrib = ZERO
    total_eps_contrib = ZERO
    yearly_breakdown = []

    for y in range(1, req.years + 1):
        if y > 1:
            basic = basic * (ONE + growth)
        emp_m = basic * emp_pct
        empr_total_m = basic * empr_pct
        eps_wage = min(basic, Decimal("15000")) if req.apply_eps_wage_cap else basic
        eps_m = min(empr_total_m, eps_wage * Decimal("0.0833"))
        empr_epf_m = max(ZERO, empr_total_m - eps_m)

        yr_interest = ZERO
        for _ in range(12):
            total_emp_contrib += emp_m
            total_empr_epf_contrib += empr_epf_m
            total_eps_contrib += eps_m
            monthly_epf_add = emp_m + empr_epf_m
            # EPFO calculates interest on monthly running balance and credits annually
            yr_interest += (balance + monthly_epf_add) * m_rate
            balance += monthly_epf_add
        balance += yr_interest

        yearly_breakdown.append(
            {
                "year": y,
                "monthly_basic": money_float(basic),
                "annual_employee_epf": money_float(emp_m * TWELVE),
                "annual_employer_epf": money_float(empr_epf_m * TWELVE),
                "annual_interest": money_float(yr_interest),
                "ending_epf_balance": money_float(balance),
            }
        )

    total_contributions = to_decimal(req.current_epf_balance) + total_emp_contrib + total_empr_epf_contrib
    total_interest = round_money(balance - total_contributions)

    return {
        "financial_year": req.financial_year,
        "epf_interest_rate_percent": float(rule["rate"]),
        "rule_reference": rule["reference"],
        "effective_from": rule["effective_from"],
        "maturity_epf_corpus": money_float(balance),
        "total_employee_contribution": money_float(total_emp_contrib),
        "total_employer_epf_contribution": money_float(total_empr_epf_contrib),
        "total_eps_pension_contribution": money_float(total_eps_contrib),
        "total_interest_earned": money_float(total_interest),
        "yearly_breakdown": yearly_breakdown,
        "assumptions": [
            f"Rule source: {rule['reference']} (effective {rule['effective_from']}).",
            "Interest accrues on monthly running EPF balance and is credited at year-end.",
            "EPS diversion is 8.33% capped at ₹15,000 basic+DA wage ceiling when enabled (max ₹1,250/month).",
        ],
        "formula": "Annual Interest = sum_{m=1..12} (Running Balance_m * r_epf / 12); credited annually.",
        "chart_data": {
            "composition": {
                "labels": ["Employee Contribution", "Employer EPF", "Interest Earned"],
                "values": [
                    money_float(total_emp_contrib),
                    money_float(total_empr_epf_contrib),
                    money_float(total_interest),
                ],
            },
            "yearly": {
                "labels": [f"Year {row['year']}" for row in yearly_breakdown],
                "ending_epf_balance": [row["ending_epf_balance"] for row in yearly_breakdown],
            },
        },
    }


def calculate_take_home_salary(req: TakeHomeSalaryCalcRequest) -> Dict[str, Any]:
    """Calculate Indian monthly & annual take-home salary from CTC using verified tax & EPF rules."""
    if req.financial_year not in SUPPORTED_TAX_RULES or req.financial_year not in SUPPORTED_EPF_RULES:
        raise RuleUnavailableError(
            "Take-Home Salary Calculator",
            req.financial_year,
            "Both verified Income Tax slabs and EPF statutory rules are required for the selected financial year.",
        )

    ctc = to_decimal(req.annual_ctc)
    basic_annual = ctc * to_decimal(req.basic_percent_of_ctc) / HUNDRED
    basic_monthly = basic_annual / TWELVE

    employee_epf_monthly = basic_monthly * Decimal("0.12")
    employer_epf_total_monthly = basic_monthly * Decimal("0.12")
    if req.apply_eps_wage_cap:
        # Cap employee/employer statutory minimum option note while keeping 12% of basic as standard payroll
        employer_epf_in_ctc = employer_epf_total_monthly * TWELVE
    else:
        employer_epf_in_ctc = employer_epf_total_monthly * TWELVE

    gross_salary = ctc - employer_epf_in_ctc if req.include_employer_epf_in_ctc else ctc
    gross_salary = max(ZERO, gross_salary)

    tax_res = calculate_income_tax(
        IncomeTaxCalcRequest(
            financial_year=req.financial_year,
            regime=req.regime,
            annual_gross_income=money_float(gross_salary),
            is_salaried=True,
            deduction_80c=req.deduction_80c,
            deduction_80d=req.deduction_80d,
        )
    )
    annual_tax = to_decimal(tax_res["total_tax_payable"])
    annual_employee_epf = round_money(employee_epf_monthly * TWELVE)
    annual_pt = round_money(to_decimal(req.monthly_professional_tax) * TWELVE)

    annual_take_home = max(ZERO, round_money(gross_salary - annual_tax - annual_employee_epf - annual_pt))
    monthly_take_home = round_money(annual_take_home / TWELVE)

    return {
        "financial_year": req.financial_year,
        "regime": req.regime,
        "rule_reference": tax_res["rule_reference"],
        "annual_ctc": money_float(ctc),
        "gross_salary": money_float(gross_salary),
        "annual_employer_epf": money_float(employer_epf_in_ctc if req.include_employer_epf_in_ctc else ZERO),
        "annual_employee_epf": money_float(annual_employee_epf),
        "annual_professional_tax": money_float(annual_pt),
        "annual_income_tax": money_float(annual_tax),
        "annual_take_home": money_float(annual_take_home),
        "monthly_take_home": money_float(monthly_take_home),
        "assumptions": [
            f"Basic assumed at {req.basic_percent_of_ctc}% of CTC; Employee & Employer EPF at 12% of Basic.",
            f"Professional Tax assumed at ₹{req.monthly_professional_tax:,.2f}/month.",
            f"Income Tax calculated under {req.regime.upper()} regime for FY {req.financial_year}.",
        ],
        "formula": "Annual Take-Home = Gross Salary - Employee EPF - Professional Tax - Income Tax",
        "chart_data": {
            "composition": {
                "labels": ["Annual Take-Home", "Income Tax", "Employee EPF", "Employer EPF", "Professional Tax"],
                "values": [
                    money_float(annual_take_home),
                    money_float(annual_tax),
                    money_float(annual_employee_epf),
                    money_float(employer_epf_in_ctc if req.include_employer_epf_in_ctc else ZERO),
                    money_float(annual_pt),
                ],
            }
        },
    }


CALCULATOR_CATALOG: List[Dict[str, Any]] = [
    # Investments (8)
    {"slug": "sip", "category": "investments", "popular": True, "topic_id": "mutual_funds", "lesson_slug": "sip-power-of-compounding", "glossary_terms": ["sip", "nav", "compounding"], "endpoint": "/calculate/sip"},
    {"slug": "step-up-sip", "category": "investments", "popular": True, "topic_id": "mutual_funds", "lesson_slug": "sip-power-of-compounding", "glossary_terms": ["sip", "compounding"], "endpoint": "/calculate/step-up-sip"},
    {"slug": "lumpsum", "category": "investments", "popular": False, "topic_id": "mutual_funds", "lesson_slug": "mutual-funds-basics", "glossary_terms": ["mutual_funds", "nav"], "endpoint": "/calculate/lumpsum"},
    {"slug": "swp", "category": "investments", "popular": False, "topic_id": "retirement", "lesson_slug": "retirement-withdrawal-swp", "glossary_terms": ["liquidity", "compounding"], "endpoint": "/calculate/swp"},
    {"slug": "compound-interest", "category": "investments", "popular": True, "topic_id": "personal_finance", "lesson_slug": "power-of-compounding", "glossary_terms": ["compounding"], "endpoint": "/calculate/compound-interest"},
    {"slug": "cagr", "category": "investments", "popular": False, "topic_id": "stock_market", "lesson_slug": "understanding-cagr-and-roi", "glossary_terms": ["equity", "volatility"], "endpoint": "/calculate/cagr"},
    {"slug": "roi", "category": "investments", "popular": False, "topic_id": "stock_market", "lesson_slug": "understanding-cagr-and-roi", "glossary_terms": ["equity", "capital_gains"], "endpoint": "/calculate/roi"},
    {"slug": "dividend-income", "category": "investments", "popular": False, "topic_id": "stock_market", "lesson_slug": "dividends-and-shareholder-yield", "glossary_terms": ["dividends", "equity"], "endpoint": "/calculate/dividend-income"},
    # Banking & Borrowing (8)
    {"slug": "emi", "category": "banking_borrowing", "popular": True, "topic_id": "interest_rates", "lesson_slug": "how-repo-rate-changes-your-emi", "glossary_terms": ["repo_rate", "credit_score"], "endpoint": "/calculate/emi"},
    {"slug": "home-loan", "category": "banking_borrowing", "popular": True, "topic_id": "banking", "lesson_slug": "home-loan-amortization-explained", "glossary_terms": ["repo_rate", "liquidity"], "endpoint": "/calculate/home-loan"},
    {"slug": "car-loan", "category": "banking_borrowing", "popular": False, "topic_id": "banking", "lesson_slug": "smart-borrowing-habits", "glossary_terms": ["credit_score"], "endpoint": "/calculate/car-loan"},
    {"slug": "education-loan", "category": "banking_borrowing", "popular": False, "topic_id": "banking", "lesson_slug": "education-loan-moratorium", "glossary_terms": ["compounding", "credit_score"], "endpoint": "/calculate/education-loan"},
    {"slug": "prepayment", "category": "banking_borrowing", "popular": False, "topic_id": "banking", "lesson_slug": "home-loan-amortization-explained", "glossary_terms": ["repo_rate", "liquidity"], "endpoint": "/calculate/prepayment"},
    {"slug": "fixed-deposit", "category": "banking_borrowing", "popular": True, "topic_id": "banking", "lesson_slug": "fd-vs-rd-vs-debt-funds", "glossary_terms": ["compounding", "liquidity"], "endpoint": "/calculate/fixed-deposit"},
    {"slug": "recurring-deposit", "category": "banking_borrowing", "popular": False, "topic_id": "banking", "lesson_slug": "fd-vs-rd-vs-debt-funds", "glossary_terms": ["compounding"], "endpoint": "/calculate/recurring-deposit"},
    {"slug": "credit-card-interest", "category": "banking_borrowing", "popular": False, "topic_id": "personal_finance", "lesson_slug": "credit-card-debt-trap", "glossary_terms": ["credit_score", "compounding"], "endpoint": "/calculate/credit-card-interest"},
    # Personal Finance (8)
    {"slug": "monthly-budget", "category": "personal_finance", "popular": True, "topic_id": "personal_finance", "lesson_slug": "zero-based-and-50-30-20-budgeting", "glossary_terms": ["emergency_fund"], "endpoint": "/calculate/budget"},
    {"slug": "emergency-fund", "category": "personal_finance", "popular": True, "topic_id": "personal_finance", "lesson_slug": "building-your-emergency-fund", "glossary_terms": ["emergency_fund", "liquidity"], "endpoint": "/calculate/emergency-fund"},
    {"slug": "inflation", "category": "personal_finance", "popular": True, "topic_id": "inflation", "lesson_slug": "inflation-and-purchasing-power", "glossary_terms": ["inflation", "cpi"], "endpoint": "/calculate/inflation"},
    {"slug": "retirement", "category": "personal_finance", "popular": True, "topic_id": "retirement", "lesson_slug": "retirement-corpus-planning", "glossary_terms": ["inflation", "compounding"], "endpoint": "/calculate/retirement"},
    {"slug": "financial-goals", "category": "personal_finance", "popular": False, "topic_id": "personal_finance", "lesson_slug": "goal-based-investing-india", "glossary_terms": ["sip", "inflation"], "endpoint": "/calculate/financial-goals"},
    {"slug": "net-worth", "category": "personal_finance", "popular": False, "topic_id": "personal_finance", "lesson_slug": "tracking-net-worth", "glossary_terms": ["liquidity", "equity"], "endpoint": "/calculate/net-worth"},
    {"slug": "expense-impact", "category": "personal_finance", "popular": False, "topic_id": "inflation", "lesson_slug": "inflation-and-purchasing-power", "glossary_terms": ["inflation", "cpi"], "endpoint": "/calculate/expense-impact"},
    {"slug": "salary-allocation", "category": "personal_finance", "popular": False, "topic_id": "personal_finance", "lesson_slug": "zero-based-and-50-30-20-budgeting", "glossary_terms": ["emergency_fund"], "endpoint": "/calculate/salary-allocation"},
    # Rule-Dependent Tools (3)
    {"slug": "income-tax", "category": "rule_dependent", "popular": True, "topic_id": "taxation", "lesson_slug": "old-vs-new-tax-regime-india", "glossary_terms": ["capital_gains"], "endpoint": "/calculate/income-tax", "supported_financial_years": ["2025-26", "2024-25"]},
    {"slug": "epf", "category": "rule_dependent", "popular": False, "topic_id": "retirement", "lesson_slug": "epf-ppf-and-nps-basics", "glossary_terms": ["compounding"], "endpoint": "/calculate/epf", "supported_financial_years": ["2024-25", "2025-26"]},
    {"slug": "take-home-salary", "category": "rule_dependent", "popular": True, "topic_id": "taxation", "lesson_slug": "decoding-your-ctc-and-payslip", "glossary_terms": ["capital_gains"], "endpoint": "/calculate/take-home-salary", "supported_financial_years": ["2025-26", "2024-25"]},
]
