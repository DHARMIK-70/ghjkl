"""Calculator Center routes covering catalog, all 27 tools, and consent-gated saves."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.learning import LearnSavedCalculation
from backend.repositories import saved_repo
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
    SaveCalculationRequest,
    StepUpSIPCalcRequest,
    TakeHomeSalaryCalcRequest,
)
from backend.services import calculation_engine as engine
from backend.services.auth_service import AuthenticatedUser, get_current_user
from backend.utils.decimal_math import round_money
from backend.utils.ist_time import to_ist_iso
from backend.utils.response import error_response, success_response

router = APIRouter(tags=["Calculators"])


@router.get("/calculators")
def get_calculator_catalog(
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
):
    """List all 27 calculators with categories, popular tags, glossary & lesson links."""
    items = engine.CALCULATOR_CATALOG
    if category:
        items = [c for c in items if c["category"] == category]
    if search:
        q = search.strip().lower()
        items = [
            c
            for c in items
            if q in c["slug"] or q in c["category"] or q in c["topic_id"]
        ]
    return success_response(
        data={
            "total": len(items),
            "categories": ["investments", "banking_borrowing", "personal_finance", "rule_dependent"],
            "calculators": items,
        },
        message="Calculator catalog retrieved",
    )


def _run_calc(fn, payload):
    try:
        result = fn(payload)
        return success_response(data=result, message="Calculation completed")
    except engine.RuleUnavailableError as exc:
        return error_response(
            code="RULE_UNAVAILABLE",
            message=str(exc),
            status_code=422,
            details={
                "tool": exc.tool,
                "financial_year": exc.financial_year,
                "missing_details": exc.missing_details,
            },
        )
    except ValueError as exc:
        return error_response(code="VALIDATION_ERROR", message=str(exc), status_code=422)


# --- 4+1 Shared & Core Contracts ---
@router.post("/calculate/emi")
def post_calculate_emi(payload: EMICalcRequest):
    return _run_calc(engine.calculate_emi, payload)


@router.post("/calculate/expense-impact")
def post_calculate_expense_impact(payload: ExpenseImpactCalcRequest):
    return _run_calc(engine.calculate_expense_impact, payload)


@router.post("/calculate/inflation")
def post_calculate_inflation(payload: InflationCalcRequest):
    return _run_calc(engine.calculate_inflation, payload)


@router.post("/calculate/budget")
def post_calculate_budget(payload: BudgetCalcRequest):
    return _run_calc(engine.calculate_budget, payload)


@router.post("/calculate/monthly-budget")
def post_calculate_monthly_budget_alias(payload: BudgetCalcRequest):
    return _run_calc(engine.calculate_budget, payload)


@router.post("/calculate/sip")
def post_calculate_sip(payload: SIPCalcRequest):
    return _run_calc(engine.calculate_sip, payload)


# --- Remaining Investment Tools ---
@router.post("/calculate/step-up-sip")
def post_calculate_step_up_sip(payload: StepUpSIPCalcRequest):
    return _run_calc(engine.calculate_step_up_sip, payload)


@router.post("/calculate/lumpsum")
def post_calculate_lumpsum(payload: LumpsumCalcRequest):
    return _run_calc(engine.calculate_lumpsum, payload)


@router.post("/calculate/swp")
def post_calculate_swp(payload: SWPCalcRequest):
    return _run_calc(engine.calculate_swp, payload)


@router.post("/calculate/compound-interest")
def post_calculate_compound_interest(payload: CompoundInterestCalcRequest):
    return _run_calc(engine.calculate_compound_interest, payload)


@router.post("/calculate/cagr")
def post_calculate_cagr(payload: CAGRCalcRequest):
    return _run_calc(engine.calculate_cagr, payload)


@router.post("/calculate/roi")
def post_calculate_roi(payload: ROICalcRequest):
    return _run_calc(engine.calculate_roi, payload)


@router.post("/calculate/dividend-income")
def post_calculate_dividend_income(payload: DividendIncomeCalcRequest):
    return _run_calc(engine.calculate_dividend_income, payload)


# --- Remaining Banking & Borrowing Tools ---
@router.post("/calculate/home-loan")
def post_calculate_home_loan(payload: HomeLoanCalcRequest):
    return _run_calc(engine.calculate_home_loan, payload)


@router.post("/calculate/car-loan")
def post_calculate_car_loan(payload: CarLoanCalcRequest):
    return _run_calc(engine.calculate_car_loan, payload)


@router.post("/calculate/education-loan")
def post_calculate_education_loan(payload: EducationLoanCalcRequest):
    return _run_calc(engine.calculate_education_loan, payload)


@router.post("/calculate/prepayment")
def post_calculate_prepayment(payload: PrepaymentCalcRequest):
    return _run_calc(engine.calculate_prepayment, payload)


@router.post("/calculate/fixed-deposit")
def post_calculate_fixed_deposit(payload: FixedDepositCalcRequest):
    return _run_calc(engine.calculate_fixed_deposit, payload)


@router.post("/calculate/recurring-deposit")
def post_calculate_recurring_deposit(payload: RecurringDepositCalcRequest):
    return _run_calc(engine.calculate_recurring_deposit, payload)


@router.post("/calculate/credit-card-interest")
def post_calculate_credit_card_interest(payload: CreditCardInterestCalcRequest):
    return _run_calc(engine.calculate_credit_card_interest, payload)


# --- Remaining Personal Finance Tools ---
@router.post("/calculate/emergency-fund")
def post_calculate_emergency_fund(payload: EmergencyFundCalcRequest):
    return _run_calc(engine.calculate_emergency_fund, payload)


@router.post("/calculate/retirement")
def post_calculate_retirement(payload: RetirementCalcRequest):
    return _run_calc(engine.calculate_retirement, payload)


@router.post("/calculate/financial-goals")
def post_calculate_financial_goals(payload: FinancialGoalsCalcRequest):
    return _run_calc(engine.calculate_financial_goals, payload)


@router.post("/calculate/net-worth")
def post_calculate_net_worth(payload: NetWorthCalcRequest):
    return _run_calc(engine.calculate_net_worth, payload)


@router.post("/calculate/salary-allocation")
def post_calculate_salary_allocation(payload: SalaryAllocationCalcRequest):
    return _run_calc(engine.calculate_salary_allocation, payload)


# --- Rule-Dependent Tools ---
@router.post("/calculate/income-tax")
def post_calculate_income_tax(payload: IncomeTaxCalcRequest):
    return _run_calc(engine.calculate_income_tax, payload)


@router.post("/calculate/epf")
def post_calculate_epf(payload: EPFCalcRequest):
    return _run_calc(engine.calculate_epf, payload)


@router.post("/calculate/take-home-salary")
def post_calculate_take_home_salary(payload: TakeHomeSalaryCalcRequest):
    return _run_calc(engine.calculate_take_home_salary, payload)


# --- Protected Saved Calculations (Consent-Gated) ---
@router.get("/calculators/saved")
def get_saved_calculations(
    calculator_type: Optional[str] = Query(None),
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = saved_repo.list_saved_calculations(db, user.id, calculator_type=calculator_type)
    items = [
        {
            "id": r.id,
            "calculator_type": r.calculator_type,
            "title": r.title,
            "primary_amount": float(r.primary_amount),
            "inputs": r.inputs_json,
            "outputs": r.outputs_json,
            "created_at": to_ist_iso(r.created_at),
        }
        for r in rows
    ]
    return success_response(data={"saved_calculations": items}, message="Saved calculations fetched")


@router.post("/calculators/saved")
def create_saved_calculation(
    payload: SaveCalculationRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.consent_granted:
        return error_response(
            code="CONSENT_REQUIRED",
            message="Explicit user consent is required before saving calculation inputs.",
            status_code=400,
        )
    row = LearnSavedCalculation(
        user_id=user.id,
        calculator_type=payload.calculator_type,
        title=payload.title,
        primary_amount=round_money(payload.primary_amount),
        inputs_json=payload.inputs_json,
        outputs_json=payload.outputs_json,
        consent_granted=True,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return success_response(
        data={"id": row.id, "calculator_type": row.calculator_type, "title": row.title},
        message="Calculation saved",
        status_code=201,
    )


@router.delete("/calculators/saved/{calc_id}")
def delete_saved_calculation(
    calc_id: int,
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = db.scalar(
        select(LearnSavedCalculation).where(
            LearnSavedCalculation.id == calc_id,
            LearnSavedCalculation.user_id == user.id,
        )
    )
    if row is None:
        return error_response(code="NOT_FOUND", message="Saved calculation not found.", status_code=404)
    db.delete(row)
    db.commit()
    return success_response(data={"deleted_id": calc_id}, message="Saved calculation deleted")
