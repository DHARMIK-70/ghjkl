"""Pydantic schemas for What-If Simulator and Financial Stress Test."""

from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, Field


class SimulatorRequest(BaseModel):
    flow_type: Literal[
        "start_20_vs_30",
        "inflation_comparison",
        "income_growth_and_saving",
        "job_loss_runway",
        "loan_rate_comparison",
        "portfolio_drawdown",
        "fixed_vs_stepup_sip",
    ]
    params: Dict[str, Any] = Field(default_factory=dict)


class StressTestRequest(BaseModel):
    scenario_event: Literal[
        "job_loss",
        "medical_expense",
        "rent_increase",
        "salary_reduction",
        "inflation_spike",
        "rate_hike",
        "family_emergency",
    ]
    monthly_income: float = Field(..., ge=0, le=100_000_000)
    essential_expenses: float = Field(..., ge=0, le=100_000_000)
    optional_expenses: float = Field(0.0, ge=0, le=100_000_000)
    monthly_emi: float = Field(0.0, ge=0, le=100_000_000)
    expenses_include_emi: bool = False
    liquid_savings: float = Field(..., ge=0, le=1_000_000_000)
    monthly_investment: float = Field(0.0, ge=0, le=100_000_000)
    duration_months: int = Field(6, ge=1, le=60)
    shock_amount: float = Field(0.0, ge=0, le=1_000_000_000)
    income_drop_percent: float = Field(0.0, ge=0, le=100)
    expense_increase_percent: float = Field(0.0, ge=0, le=500)
    emi_increase_amount: float = Field(0.0, ge=0, le=50_000_000)


class SaveScenarioRequest(BaseModel):
    scenario_type: str = Field(..., min_length=1, max_length=64)
    title: str = Field(..., min_length=1, max_length=160)
    headline_amount: float = Field(0.0, ge=-10_000_000_000, le=10_000_000_000)
    inputs_json: Dict[str, Any]
    outputs_json: Dict[str, Any]
    consent_granted: bool = False
