"""What-If Simulator (7 flows) and Financial Stress Test service."""

from decimal import Decimal
from typing import Any, Dict, List, Optional

from backend.schemas.calculators import EMICalcRequest, SIPCalcRequest, StepUpSIPCalcRequest
from backend.schemas.simulator import SimulatorRequest, StressTestRequest
from backend.services.calculation_engine import (
    calculate_emi,
    calculate_sip,
    calculate_step_up_sip,
)
from backend.utils.decimal_math import HUNDRED, ONE, TWELVE, ZERO, dec_pow, money_float, round_money, round_rate, to_decimal


def run_simulation(req: SimulatorRequest) -> Dict[str, Any]:
    """Execute one of the 7 What-If Simulator flows."""
    flow = req.flow_type
    p = req.params

    if flow == "start_20_vs_30":
        monthly_sip = float(p.get("monthly_sip", 5000))
        annual_return = float(p.get("annual_return", 12.0))
        retirement_age = int(p.get("retirement_age", 60))
        early_age = int(p.get("early_start_age", 20))
        late_age = int(p.get("late_start_age", 30))
        if early_age >= retirement_age or late_age >= retirement_age or early_age >= late_age:
            raise ValueError("Ensure early_start_age < late_start_age < retirement_age.")

        early_years = retirement_age - early_age
        late_years = retirement_age - late_age
        early_res = calculate_sip(SIPCalcRequest(monthly_investment=monthly_sip, annual_return=annual_return, years=early_years))
        late_res = calculate_sip(SIPCalcRequest(monthly_investment=monthly_sip, annual_return=annual_return, years=late_years))

        cost_of_delay = round_money(to_decimal(early_res["maturity_value"]) - to_decimal(late_res["maturity_value"]))
        return {
            "flow_type": flow,
            "scenario_a": {
                "label": f"Start at Age {early_age}",
                "start_age": early_age,
                "retirement_age": retirement_age,
                "investment_years": early_years,
                "total_invested": early_res["total_invested"],
                "wealth_gained": early_res["estimated_returns"],
                "final_value": early_res["maturity_value"],
            },
            "scenario_b": {
                "label": f"Start at Age {late_age}",
                "start_age": late_age,
                "retirement_age": retirement_age,
                "investment_years": late_years,
                "total_invested": late_res["total_invested"],
                "wealth_gained": late_res["estimated_returns"],
                "final_value": late_res["maturity_value"],
            },
            "cost_of_delay": money_float(cost_of_delay),
            "assumptions": [
                f"Both investors invest ₹{monthly_sip:,.0f}/month until age {retirement_age} at an illustrative {annual_return}% p.a.",
                "Returns are hypothetical and not guaranteed.",
            ],
            "chart_data": {
                "labels": [f"Start Age {early_age}", f"Start Age {late_age}"],
                "total_invested": [early_res["total_invested"], late_res["total_invested"]],
                "wealth_gained": [early_res["estimated_returns"], late_res["estimated_returns"]],
                "final_value": [early_res["maturity_value"], late_res["maturity_value"]],
            },
        }

    if flow == "inflation_comparison":
        amount = to_decimal(p.get("current_amount", 100000))
        years = int(p.get("years", 10))
        custom_rate = float(p.get("custom_rate", 10.0))
        if years < 1 or years > 80:
            raise ValueError("Years must be between 1 and 80.")
        rates = [4.0, 6.0, 8.0, custom_rate]
        scenarios = []
        for idx, r in enumerate(rates):
            r_dec = to_decimal(r) / HUNDRED
            factor = dec_pow(ONE + r_dec, years)
            future_cost = round_money(amount * factor)
            purchasing_power = round_money(amount / factor) if factor > ZERO else ZERO
            scenarios.append(
                {
                    "label": f"{r:.2f}% (Custom)" if idx == 3 else f"{r:.0f}% Inflation",
                    "rate": r,
                    "future_cost": money_float(future_cost),
                    "purchasing_power": money_float(purchasing_power),
                    "erosion": money_float(amount - purchasing_power),
                }
            )
        return {
            "flow_type": flow,
            "current_amount": money_float(amount),
            "years": years,
            "scenarios": scenarios,
            "assumptions": ["Constant annual compounding across the horizon; illustrative rates only."],
            "chart_data": {
                "labels": [s["label"] for s in scenarios],
                "future_cost": [s["future_cost"] for s in scenarios],
                "purchasing_power": [s["purchasing_power"] for s in scenarios],
            },
        }

    if flow == "income_growth_and_saving":
        current_salary = to_decimal(p.get("current_monthly_salary", 60000))
        hike_pct = to_decimal(p.get("salary_increase_percent", 10.0))
        additional_income = to_decimal(p.get("additional_monthly_income", 0.0))
        current_expenses = to_decimal(p.get("current_monthly_expenses", 35000))
        lifestyle_creep_pct = to_decimal(p.get("expense_increase_percent", 3.0))
        save_share_pct = to_decimal(p.get("save_extra_income_percent", 60.0))
        invest_return = float(p.get("assumed_annual_return", 10.0))
        years = int(p.get("years", 5))

        new_salary = round_money(current_salary * (ONE + hike_pct / HUNDRED))
        new_total_income = round_money(new_salary + additional_income)
        extra_income = round_money(new_total_income - current_salary)
        new_expenses = round_money(current_expenses * (ONE + lifestyle_creep_pct / HUNDRED))
        extra_monthly_saving = round_money(max(ZERO, extra_income * save_share_pct / HUNDRED))
        total_monthly_saving = round_money(max(ZERO, new_total_income - new_expenses))
        sip_res = calculate_sip(
            SIPCalcRequest(
                monthly_investment=max(1.0, money_float(extra_monthly_saving)),
                annual_return=invest_return,
                years=max(1, years),
            )
        ) if extra_monthly_saving > ZERO else {"maturity_value": 0.0, "total_invested": 0.0, "estimated_returns": 0.0}

        return {
            "flow_type": flow,
            "previous_monthly_income": money_float(current_salary),
            "new_monthly_income": money_float(new_total_income),
            "extra_monthly_income": money_float(extra_income),
            "new_monthly_expenses": money_float(new_expenses),
            "extra_monthly_saving_planned": money_float(extra_monthly_saving),
            "total_monthly_surplus": money_float(total_monthly_saving),
            "projected_corpus_from_extra_saving": sip_res["maturity_value"],
            "years": years,
            "assumptions": [
                "Calculated strictly under user-entered salary growth, lifestyle expense, and saving-rate assumptions.",
                "Projected investment growth is illustrative only.",
            ],
            "chart_data": {
                "labels": ["Previous Income", "New Total Income", "New Expenses", "Total Monthly Surplus"],
                "values": [
                    money_float(current_salary),
                    money_float(new_total_income),
                    money_float(new_expenses),
                    money_float(total_monthly_saving),
                ],
            },
        }

    if flow == "job_loss_runway":
        essential_exp = to_decimal(p.get("monthly_essential_expenses", 30000))
        emi = to_decimal(p.get("monthly_emi", 10000))
        savings = to_decimal(p.get("emergency_savings", 200000))
        target_months = int(p.get("target_months", 6))

        monthly_burn = round_money(essential_exp + emi)
        if monthly_burn == ZERO:
            runway_months: Optional[float] = None
            shortfall = ZERO
        else:
            runway_months = float(round_rate(savings / monthly_burn))
            required = monthly_burn * Decimal(target_months)
            shortfall = round_money(max(ZERO, required - savings))

        timeline = []
        bal = savings
        for m in range(1, target_months + 1):
            bal = max(ZERO, bal - monthly_burn)
            timeline.append({"month": m, "remaining_savings": money_float(bal)})

        return {
            "flow_type": flow,
            "monthly_burn": money_float(monthly_burn),
            "emergency_savings": money_float(savings),
            "runway_months": runway_months,
            "target_months": target_months,
            "shortfall_for_target": money_float(shortfall),
            "timeline": timeline,
            "assumptions": [
                "Assumes zero salary inflow during the job-loss window and 100% continuity of essential expenses + EMIs."
            ],
            "chart_data": {
                "labels": [f"Month {row['month']}" for row in timeline],
                "remaining_savings": [row["remaining_savings"] for row in timeline],
            },
        }

    if flow == "loan_rate_comparison":
        emi_req = EMICalcRequest(
            principal=float(p.get("principal", 500000)),
            annual_rate=float(p.get("annual_rate", 8.5)),
            months=int(p.get("months", 60)),
            rate_change=float(p.get("rate_change", 0.25)),
        )
        res = calculate_emi(emi_req)
        res["flow_type"] = flow
        return res

    if flow == "portfolio_drawdown":
        portfolio_value = to_decimal(p.get("portfolio_value", 500000))
        custom_drop = float(p.get("custom_decline_percent", 15.0))
        if custom_drop < 0 or custom_drop > 100:
            raise ValueError("Custom decline percentage must be between 0 and 100.")
        drops = [10.0, 20.0, 30.0, 50.0, custom_drop]
        rows = []
        for idx, d in enumerate(drops):
            d_dec = to_decimal(d) / HUNDRED
            loss = round_money(portfolio_value * d_dec)
            remaining = round_money(portfolio_value - loss)
            gain_to_recover = (
                float(round_rate(((portfolio_value / remaining) - ONE) * HUNDRED))
                if remaining > ZERO
                else None
            )
            rows.append(
                {
                    "label": f"-{d:.1f}% (Custom)" if idx == 4 else f"-{d:.0f}% Decline",
                    "decline_percent": d,
                    "hypothetical_loss": money_float(loss),
                    "remaining_value": money_float(remaining),
                    "gain_needed_to_recover_percent": gain_to_recover,
                }
            )
        return {
            "flow_type": flow,
            "portfolio_value": money_float(portfolio_value),
            "scenarios": rows,
            "assumptions": [
                "Purely hypothetical arithmetic stress scenarios on user-entered portfolio value.",
                "Does not fetch live market quotes or recommend buying/selling.",
            ],
            "chart_data": {
                "labels": [r["label"] for r in rows],
                "remaining_value": [r["remaining_value"] for r in rows],
                "hypothetical_loss": [r["hypothetical_loss"] for r in rows],
            },
        }

    if flow == "fixed_vs_stepup_sip":
        monthly_sip = float(p.get("monthly_investment", 10000))
        step_up_pct = float(p.get("step_up_percent", 10.0))
        annual_return = float(p.get("annual_return", 12.0))
        years = int(p.get("years", 10))
        fixed = calculate_sip(SIPCalcRequest(monthly_investment=monthly_sip, annual_return=annual_return, years=years))
        stepup = calculate_step_up_sip(
            StepUpSIPCalcRequest(
                monthly_investment=monthly_sip,
                step_up_percent=step_up_pct,
                annual_return=annual_return,
                years=years,
            )
        )
        return {
            "flow_type": flow,
            "fixed_sip": {
                "total_invested": fixed["total_invested"],
                "wealth_gained": fixed["estimated_returns"],
                "maturity_value": fixed["maturity_value"],
            },
            "step_up_sip": {
                "total_invested": stepup["total_invested"],
                "wealth_gained": stepup["estimated_returns"],
                "maturity_value": stepup["maturity_value"],
                "extra_deposits": stepup["extra_deposits_from_step_up"],
                "extra_growth": stepup["extra_returns_from_step_up"],
            },
            "assumptions": [
                f"Compares flat ₹{monthly_sip:,.0f}/month vs {step_up_pct}% annual step-up over {years} years at {annual_return}% p.a."
            ],
            "chart_data": {
                "labels": [f"Year {row['year']}" for row in fixed["yearly_breakdown"]],
                "fixed_value": [row["portfolio_value"] for row in fixed["yearly_breakdown"]],
                "step_up_value": [row["portfolio_value"] for row in stepup["yearly_breakdown"]],
            },
        }

    raise ValueError(f"Unsupported simulation flow_type: {flow}")


def run_stress_test(req: StressTestRequest) -> Dict[str, Any]:
    """Run 'Can Your Finances Handle It?' stress test preventing EMI double-counting."""
    income_before = to_decimal(req.monthly_income)
    essential = to_decimal(req.essential_expenses)
    optional = to_decimal(req.optional_expenses)
    emi = to_decimal(req.monthly_emi)
    savings = to_decimal(req.liquid_savings)
    invest = to_decimal(req.monthly_investment)

    # Prevent EMI double counting when essential_expenses already includes EMI
    if req.expenses_include_emi:
        base_essential_excl_emi = max(ZERO, essential - emi)
        total_essential_and_emi_before = essential
    else:
        base_essential_excl_emi = essential
        total_essential_and_emi_before = essential + emi

    total_outflow_before = total_essential_and_emi_before + optional + invest
    net_cashflow_before = round_money(income_before - total_outflow_before)

    # Apply event-specific shocks
    income_after = income_before
    essential_after = total_essential_and_emi_before
    optional_after = optional
    one_time_shock = to_decimal(req.shock_amount)

    if req.scenario_event == "job_loss":
        drop = to_decimal(req.income_drop_percent) if req.income_drop_percent > 0 else HUNDRED
        income_after = income_before * (ONE - drop / HUNDRED)
    elif req.scenario_event == "salary_reduction":
        drop = to_decimal(req.income_drop_percent) if req.income_drop_percent > 0 else Decimal("25")
        income_after = income_before * (ONE - drop / HUNDRED)
    elif req.scenario_event in ("rent_increase", "inflation_spike"):
        inc = to_decimal(req.expense_increase_percent) if req.expense_increase_percent > 0 else Decimal("15")
        essential_after = base_essential_excl_emi * (ONE + inc / HUNDRED) + emi
    elif req.scenario_event == "rate_hike":
        emi_inc = to_decimal(req.emi_increase_amount)
        essential_after = base_essential_excl_emi + emi + emi_inc
    elif req.scenario_event in ("medical_expense", "family_emergency"):
        if one_time_shock == ZERO:
            one_time_shock = Decimal("50000")

    # During stress, pause discretionary optional & investments only if needed; report both raw & trimmed
    net_cashflow_after_full = round_money(income_after - (essential_after + optional_after + invest))
    essential_net_cashflow_after = round_money(income_after - essential_after)

    monthly_burn = max(ZERO, essential_after - income_after)
    savings_after_shock = savings - one_time_shock

    is_zero_essential = essential_after == ZERO and one_time_shock == ZERO
    if monthly_burn == ZERO and savings_after_shock >= ZERO:
        runway_months: Optional[float] = None
        estimated_shortfall = ZERO
    elif savings_after_shock <= ZERO:
        runway_months = 0.0
        estimated_shortfall = round_money(abs(savings_after_shock) + monthly_burn * Decimal(req.duration_months))
    else:
        runway_months = float(round_rate(savings_after_shock / monthly_burn))
        needed = monthly_burn * Decimal(req.duration_months)
        estimated_shortfall = round_money(max(ZERO, needed - savings_after_shock))

    status = "resilient"
    if estimated_shortfall > ZERO or (runway_months is not None and runway_months < req.duration_months):
        status = "at_risk" if (runway_months is not None and runway_months >= 2) else "critical"

    suggestions = [
        "Build a dedicated 6-month liquid emergency fund covering essential expenses + EMIs.",
        "Temporarily pausing discretionary spends and non-committed investments extends runway during income shocks.",
    ]
    if req.scenario_event in ("medical_expense", "family_emergency"):
        suggestions.append("Verify adequate health & term insurance coverage so medical shocks do not drain investments.")
    if req.scenario_event == "rate_hike":
        suggestions.append("Consider partial loan prepayment or tenure review when interest rates rise.")

    return {
        "scenario_event": req.scenario_event,
        "status": status,
        "before_cash_flow": {
            "monthly_income": money_float(income_before),
            "essential_and_emi": money_float(total_essential_and_emi_before),
            "optional_expenses": money_float(optional),
            "monthly_investment": money_float(invest),
            "net_monthly_cashflow": money_float(net_cashflow_before),
        },
        "after_cash_flow": {
            "monthly_income": money_float(income_after),
            "essential_and_emi": money_float(essential_after),
            "optional_expenses": money_float(optional_after),
            "one_time_shock": money_float(one_time_shock),
            "net_cashflow_with_all_outflows": money_float(net_cashflow_after_full),
            "net_cashflow_essentials_only": money_float(essential_net_cashflow_after),
        },
        "emergency_runway_months": runway_months,
        "is_zero_essential_spending": is_zero_essential,
        "estimated_shortfall": money_float(estimated_shortfall),
        "duration_months": req.duration_months,
        "expenses_include_emi_handled": req.expenses_include_emi,
        "educational_suggestions": suggestions,
        "recommended_lessons": [
            {"slug": "building-your-emergency-fund", "topic_id": "personal_finance"},
            {"slug": "how-repo-rate-changes-your-emi", "topic_id": "interest_rates"},
        ],
        "disclaimer": "Educational stress simulation only. This is NOT a credit score, underwriting decision, or personalized financial advice.",
        "chart_data": {
            "labels": ["Income (Before)", "Income (After)", "Essential+EMI (Before)", "Essential+EMI (After)", "Liquid Savings"],
            "values": [
                money_float(income_before),
                money_float(income_after),
                money_float(total_essential_and_emi_before),
                money_float(essential_after),
                money_float(max(ZERO, savings_after_shock)),
            ],
        },
    }
