"""Pydantic request and response schemas for the 27 calculators."""

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, model_validator


class EMICalcRequest(BaseModel):
    principal: float = Field(..., gt=0, le=1_000_000_000)
    annual_rate: float = Field(..., ge=0, le=100)
    months: int = Field(..., ge=1, le=600)
    rate_change: float = Field(0.0, ge=-50, le=50)


class ExpenseImpactCalcRequest(BaseModel):
    monthly_expense: float = Field(..., ge=0, le=100_000_000)
    percentage_change: float = Field(..., ge=-100, le=1000)


class InflationCalcRequest(BaseModel):
    current_amount: float = Field(..., ge=0, le=1_000_000_000)
    annual_inflation: float = Field(..., ge=-50, le=100)
    years: int = Field(..., ge=1, le=100)


class BudgetCalcRequest(BaseModel):
    monthly_income: float = Field(..., ge=0, le=100_000_000)
    monthly_expenses: float = Field(..., ge=0, le=100_000_000)
    monthly_investments: float = Field(..., ge=0, le=100_000_000)


class SIPCalcRequest(BaseModel):
    monthly_investment: float = Field(..., gt=0, le=100_000_000)
    annual_return: float = Field(..., ge=-99, le=100)
    years: int = Field(..., ge=1, le=60)
    timing: Literal["end", "beginning"] = "end"
    step_up_percent: float = Field(0.0, ge=0, le=100)


class StepUpSIPCalcRequest(BaseModel):
    monthly_investment: float = Field(..., gt=0, le=100_000_000)
    step_up_percent: float = Field(..., ge=0, le=100)
    annual_return: float = Field(..., ge=-99, le=100)
    years: int = Field(..., ge=1, le=60)
    timing: Literal["end", "beginning"] = "end"


class LumpsumCalcRequest(BaseModel):
    principal: float = Field(..., gt=0, le=1_000_000_000)
    annual_return: float = Field(..., ge=-99, le=100)
    years: int = Field(..., ge=1, le=60)
    compounding: Literal["annual", "quarterly", "monthly"] = "annual"


class SWPCalcRequest(BaseModel):
    initial_corpus: float = Field(..., gt=0, le=1_000_000_000)
    monthly_withdrawal: float = Field(..., ge=0, le=100_000_000)
    annual_return: float = Field(..., ge=-99, le=100)
    years: int = Field(..., ge=1, le=60)
    timing: Literal["end", "beginning"] = "end"


class CompoundInterestCalcRequest(BaseModel):
    principal: float = Field(..., gt=0, le=1_000_000_000)
    annual_rate: float = Field(..., ge=0, le=100)
    years: float = Field(..., gt=0, le=100)
    compounding_per_year: int = Field(4, ge=1, le=365)


class CAGRCalcRequest(BaseModel):
    beginning_value: float = Field(..., gt=0, le=1_000_000_000)
    ending_value: float = Field(..., ge=0, le=10_000_000_000)
    years: float = Field(..., gt=0, le=100)


class ROICalcRequest(BaseModel):
    invested_amount: float = Field(..., gt=0, le=1_000_000_000)
    returned_amount: float = Field(..., ge=0, le=10_000_000_000)
    years: Optional[float] = Field(None, gt=0, le=100)


class DividendIncomeCalcRequest(BaseModel):
    investment_amount: float = Field(..., gt=0, le=1_000_000_000)
    dividend_yield_percent: float = Field(..., ge=0, le=100)
    annual_dividend_growth: float = Field(0.0, ge=-50, le=100)
    years: int = Field(5, ge=1, le=50)
    payout_frequency: Literal["annual", "quarterly", "monthly"] = "annual"


class HomeLoanCalcRequest(BaseModel):
    property_value: float = Field(..., gt=0, le=1_000_000_000)
    down_payment: float = Field(0.0, ge=0, le=1_000_000_000)
    annual_rate: float = Field(..., ge=0, le=50)
    years: int = Field(..., ge=1, le=40)
    processing_fee_percent: float = Field(0.0, ge=0, le=10)

    @model_validator(mode="after")
    def check_down_payment(self) -> "HomeLoanCalcRequest":
        if self.down_payment >= self.property_value:
            raise ValueError("Down payment must be strictly less than property value.")
        return self


class CarLoanCalcRequest(BaseModel):
    vehicle_price: float = Field(..., gt=0, le=100_000_000)
    down_payment: float = Field(0.0, ge=0, le=100_000_000)
    annual_rate: float = Field(..., ge=0, le=50)
    years: int = Field(..., ge=1, le=15)

    @model_validator(mode="after")
    def check_down_payment(self) -> "CarLoanCalcRequest":
        if self.down_payment >= self.vehicle_price:
            raise ValueError("Down payment must be strictly less than vehicle price.")
        return self


class EducationLoanCalcRequest(BaseModel):
    principal: float = Field(..., gt=0, le=100_000_000)
    annual_rate: float = Field(..., ge=0, le=50)
    repayment_years: int = Field(..., ge=1, le=20)
    moratorium_months: int = Field(0, ge=0, le=72)
    simple_interest_during_moratorium: bool = True


class PrepaymentCalcRequest(BaseModel):
    principal: float = Field(..., gt=0, le=1_000_000_000)
    annual_rate: float = Field(..., ge=0, le=50)
    months: int = Field(..., ge=1, le=480)
    extra_monthly_emi: float = Field(0.0, ge=0, le=100_000_000)
    lump_sum_prepayment: float = Field(0.0, ge=0, le=1_000_000_000)
    prepayment_at_month: int = Field(12, ge=1, le=480)


class FixedDepositCalcRequest(BaseModel):
    principal: float = Field(..., gt=0, le=1_000_000_000)
    annual_rate: float = Field(..., ge=0, le=30)
    years: float = Field(..., gt=0, le=50)
    compounding: Literal["quarterly", "monthly", "annual"] = "quarterly"
    payout_mode: Literal["cumulative", "non_cumulative"] = "cumulative"


class RecurringDepositCalcRequest(BaseModel):
    monthly_deposit: float = Field(..., gt=0, le=100_000_000)
    annual_rate: float = Field(..., ge=0, le=30)
    months: int = Field(..., ge=3, le=360)


class CreditCardInterestCalcRequest(BaseModel):
    outstanding_balance: float = Field(..., gt=0, le=50_000_000)
    monthly_interest_rate: float = Field(..., ge=0, le=15)
    monthly_payment: float = Field(..., gt=0, le=50_000_000)


class EmergencyFundCalcRequest(BaseModel):
    monthly_essential_expenses: float = Field(..., ge=0, le=100_000_000)
    monthly_emi: float = Field(0.0, ge=0, le=100_000_000)
    months_coverage: int = Field(6, ge=1, le=36)
    current_emergency_savings: float = Field(0.0, ge=0, le=1_000_000_000)
    monthly_contribution: float = Field(0.0, ge=0, le=100_000_000)


class RetirementCalcRequest(BaseModel):
    current_age: int = Field(..., ge=18, le=80)
    retirement_age: int = Field(..., ge=25, le=85)
    life_expectancy: int = Field(85, ge=50, le=110)
    current_monthly_expenses: float = Field(..., gt=0, le=100_000_000)
    inflation_rate: float = Field(6.0, ge=0, le=30)
    pre_retirement_return: float = Field(12.0, ge=-50, le=50)
    post_retirement_return: float = Field(7.0, ge=0, le=30)
    current_savings: float = Field(0.0, ge=0, le=1_000_000_000)

    @model_validator(mode="after")
    def check_ages(self) -> "RetirementCalcRequest":
        if self.retirement_age <= self.current_age:
            raise ValueError("Retirement age must be greater than current age.")
        if self.life_expectancy <= self.retirement_age:
            raise ValueError("Life expectancy must be greater than retirement age.")
        return self


class FinancialGoalsCalcRequest(BaseModel):
    goal_name: str = Field("Education Goal", min_length=1, max_length=120)
    current_goal_cost: float = Field(..., gt=0, le=1_000_000_000)
    years: int = Field(..., ge=1, le=60)
    inflation_rate: float = Field(6.0, ge=0, le=30)
    expected_return: float = Field(11.0, ge=-50, le=50)
    existing_savings: float = Field(0.0, ge=0, le=1_000_000_000)


class NetWorthCalcRequest(BaseModel):
    liquid_assets: float = Field(0.0, ge=0, le=10_000_000_000)
    investments: float = Field(0.0, ge=0, le=10_000_000_000)
    property_and_other_assets: float = Field(0.0, ge=0, le=10_000_000_000)
    home_and_other_loans: float = Field(0.0, ge=0, le=10_000_000_000)
    credit_card_and_short_debt: float = Field(0.0, ge=0, le=10_000_000_000)


class SalaryAllocationCalcRequest(BaseModel):
    monthly_net_income: float = Field(..., ge=0, le=100_000_000)
    needs_percent: float = Field(50.0, ge=0, le=100)
    wants_percent: float = Field(30.0, ge=0, le=100)
    savings_percent: float = Field(20.0, ge=0, le=100)

    @model_validator(mode="after")
    def check_total_100(self) -> "SalaryAllocationCalcRequest":
        total = round(self.needs_percent + self.wants_percent + self.savings_percent, 4)
        if abs(total - 100.0) > 0.01:
            raise ValueError("Allocation percentages must sum to 100%.")
        return self


class IncomeTaxCalcRequest(BaseModel):
    financial_year: str = Field("2025-26", min_length=4, max_length=16)
    regime: Literal["new", "old"] = "new"
    annual_gross_income: float = Field(..., ge=0, le=10_000_000_000)
    age_category: Literal["below_60", "senior_60_80", "super_senior_80_plus"] = "below_60"
    is_salaried: bool = True
    deduction_80c: float = Field(0.0, ge=0, le=500_000)
    deduction_80d: float = Field(0.0, ge=0, le=200_000)
    hra_exemption: float = Field(0.0, ge=0, le=10_000_000)
    nps_80ccd_1b: float = Field(0.0, ge=0, le=50_000)


class EPFCalcRequest(BaseModel):
    financial_year: str = Field("2024-25", min_length=4, max_length=16)
    monthly_basic_da: float = Field(..., gt=0, le=50_000_000)
    employee_percent: float = Field(12.0, ge=12, le=100)
    employer_percent: float = Field(12.0, ge=0, le=100)
    annual_salary_growth: float = Field(5.0, ge=0, le=50)
    years: int = Field(..., ge=1, le=45)
    current_epf_balance: float = Field(0.0, ge=0, le=1_000_000_000)
    apply_eps_wage_cap: bool = True


class TakeHomeSalaryCalcRequest(BaseModel):
    financial_year: str = Field("2025-26", min_length=4, max_length=16)
    regime: Literal["new", "old"] = "new"
    annual_ctc: float = Field(..., gt=0, le=1_000_000_000)
    basic_percent_of_ctc: float = Field(40.0, ge=10, le=80)
    include_employer_epf_in_ctc: bool = True
    apply_eps_wage_cap: bool = True
    monthly_professional_tax: float = Field(200.0, ge=0, le=5000)
    deduction_80c: float = Field(0.0, ge=0, le=150_000)
    deduction_80d: float = Field(0.0, ge=0, le=100_000)


class SaveCalculationRequest(BaseModel):
    calculator_type: str = Field(..., min_length=1, max_length=64)
    title: str = Field(..., min_length=1, max_length=160)
    primary_amount: float = Field(0.0, ge=0, le=10_000_000_000)
    inputs_json: Dict[str, Any]
    outputs_json: Dict[str, Any]
    consent_granted: bool = False
