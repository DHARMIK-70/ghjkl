"""Tests for all 27 calculators, 4 shared POST contracts, acceptance checks, and boundary conditions."""


def test_emi_acceptance_and_zero_interest(client):
    # Acceptance check 1: 5,00,000 at 8.50% for 60 months +0.25%
    resp = client.post(
        "/api/v1/learning/calculate/emi",
        json={"principal": 500000, "annual_rate": 8.5, "months": 60, "rate_change": 0.25},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    data = body["data"]
    assert abs(data["previous_emi"] - 10258.27) <= 0.02
    assert abs(data["new_emi"] - 10318.62) <= 0.02
    assert abs(data["monthly_difference"] - 60.35) <= 0.02
    assert data["previous_total_interest"] < data["new_total_interest"]
    assert len(data["assumptions"]) >= 1

    # Acceptance check 2: 0% interest ₹12,000 over 12 months = ₹1,000 EMI
    zero_resp = client.post(
        "/api/v1/learning/calculate/emi",
        json={"principal": 12000, "annual_rate": 0, "months": 12, "rate_change": 0},
    )
    assert zero_resp.status_code == 200
    z_data = zero_resp.json()["data"]
    assert z_data["previous_emi"] == 1000.0
    assert z_data["previous_total_interest"] == 0.0

    # Remaining tenure < 12 months distinguishes annualized vs actual remaining difference
    short_resp = client.post(
        "/api/v1/learning/calculate/emi",
        json={"principal": 100000, "annual_rate": 10.0, "months": 6, "rate_change": 1.0},
    )
    assert short_resp.status_code == 200
    s_data = short_resp.json()["data"]
    assert s_data["remaining_months_difference"] == round(s_data["monthly_difference"] * 6, 2)
    assert s_data["annualized_monthly_difference"] == round(s_data["monthly_difference"] * 12, 2)
    assert s_data["annual_difference"] == s_data["remaining_months_difference"]


def test_expense_impact_acceptance(client):
    resp = client.post(
        "/api/v1/learning/calculate/expense-impact",
        json={"monthly_expense": 4000, "percentage_change": 10},
    )
    assert resp.status_code == 200
    d = resp.json()["data"]
    assert d["previous_expense"] == 4000.0
    assert d["new_expense"] == 4400.0
    assert d["monthly_difference"] == 400.0
    assert d["annual_difference"] == 4800.0


def test_budget_acceptance_and_zero_income(client):
    resp = client.post(
        "/api/v1/learning/calculate/budget",
        json={"monthly_income": 54000, "monthly_expenses": 25000, "monthly_investments": 5000},
    )
    assert resp.status_code == 200
    d = resp.json()["data"]
    assert d["remaining_balance"] == 24000.0
    assert d["annual_remaining_balance"] == 288000.0

    zero_inc = client.post(
        "/api/v1/learning/calculate/budget",
        json={"monthly_income": 0, "monthly_expenses": 5000, "monthly_investments": 0},
    )
    assert zero_inc.status_code == 200
    zd = zero_inc.json()["data"]
    assert zd["remaining_balance"] == -5000.0
    assert zd["expense_ratio"] == 0.0
    assert zd["investment_ratio"] == 0.0


def test_inflation_acceptance_and_zero_rate(client):
    zero_inf = client.post(
        "/api/v1/learning/calculate/inflation",
        json={"current_amount": 100000, "annual_inflation": 0, "years": 10},
    )
    assert zero_inf.status_code == 200
    zd = zero_inf.json()["data"]
    assert zd["future_cost"] == 100000.0
    assert zd["difference"] == 0.0
    assert zd["purchasing_power"] == 100000.0
    assert len(zd["yearly_breakdown"]) == 10

    pos_inf = client.post(
        "/api/v1/learning/calculate/inflation",
        json={"current_amount": 100000, "annual_inflation": 6, "years": 10},
    )
    assert pos_inf.status_code == 200
    pd = pos_inf.json()["data"]
    assert pd["future_cost"] > 179000.0
    assert pd["purchasing_power"] < 56000.0


def test_sip_acceptance_beginning_and_negative_return(client):
    # Acceptance check: end-of-month SIP ₹1,000 for 12 months (1 yr) at 0% = ₹12,000
    zero_sip = client.post(
        "/api/v1/learning/calculate/sip",
        json={"monthly_investment": 1000, "annual_return": 0, "years": 1, "timing": "end"},
    )
    assert zero_sip.status_code == 200
    assert zero_sip.json()["data"]["maturity_value"] == 12000.0

    # Beginning vs end timing & negative return
    beg_sip = client.post(
        "/api/v1/learning/calculate/sip",
        json={"monthly_investment": 5000, "annual_return": 12, "years": 5, "timing": "beginning"},
    )
    end_sip = client.post(
        "/api/v1/learning/calculate/sip",
        json={"monthly_investment": 5000, "annual_return": 12, "years": 5, "timing": "end"},
    )
    assert beg_sip.json()["data"]["maturity_value"] > end_sip.json()["data"]["maturity_value"]

    neg_sip = client.post(
        "/api/v1/learning/calculate/sip",
        json={"monthly_investment": 1000, "annual_return": -12, "years": 2, "timing": "end"},
    )
    assert neg_sip.status_code == 200
    assert neg_sip.json()["data"]["maturity_value"] < 24000.0


def test_remaining_investment_and_banking_tools(client):
    # Catalog contains all 27 tools
    cat = client.get("/api/v1/learning/calculators")
    assert cat.status_code == 200
    assert cat.json()["data"]["total"] == 27

    cases = [
        ("/calculate/step-up-sip", {"monthly_investment": 10000, "step_up_percent": 10, "annual_return": 12, "years": 5}),
        ("/calculate/lumpsum", {"principal": 100000, "annual_return": 12, "years": 5, "compounding": "quarterly"}),
        ("/calculate/swp", {"initial_corpus": 100000, "monthly_withdrawal": 12000, "annual_return": 0, "years": 2}),
        ("/calculate/compound-interest", {"principal": 100000, "annual_rate": 8, "years": 5, "compounding_per_year": 4}),
        ("/calculate/cagr", {"beginning_value": 100000, "ending_value": 80000, "years": 2}),
        ("/calculate/roi", {"invested_amount": 50000, "returned_amount": 65000, "years": 2}),
        ("/calculate/dividend-income", {"investment_amount": 500000, "dividend_yield_percent": 4, "annual_dividend_growth": 5, "years": 5}),
        ("/calculate/home-loan", {"property_value": 5000000, "down_payment": 1000000, "annual_rate": 8.5, "years": 20}),
        ("/calculate/car-loan", {"vehicle_price": 1000000, "down_payment": 200000, "annual_rate": 9, "years": 5}),
        ("/calculate/education-loan", {"principal": 1000000, "annual_rate": 9.5, "repayment_years": 7, "moratorium_months": 24}),
        ("/calculate/prepayment", {"principal": 2000000, "annual_rate": 8.5, "months": 180, "extra_monthly_emi": 2000, "lump_sum_prepayment": 50000, "prepayment_at_month": 12}),
        ("/calculate/fixed-deposit", {"principal": 100000, "annual_rate": 7.0, "years": 3, "compounding": "quarterly"}),
        ("/calculate/recurring-deposit", {"monthly_deposit": 5000, "annual_rate": 7.0, "months": 24}),
        ("/calculate/credit-card-interest", {"outstanding_balance": 50000, "monthly_interest_rate": 3.5, "monthly_payment": 1000}),
        ("/calculate/emergency-fund", {"monthly_essential_expenses": 30000, "monthly_emi": 10000, "months_coverage": 6, "current_emergency_savings": 100000, "monthly_contribution": 10000}),
        ("/calculate/retirement", {"current_age": 30, "retirement_age": 60, "life_expectancy": 85, "current_monthly_expenses": 40000}),
        ("/calculate/financial-goals", {"goal_name": "Car", "current_goal_cost": 800000, "years": 5}),
        ("/calculate/net-worth", {"liquid_assets": 200000, "investments": 800000, "home_and_other_loans": 300000}),
        ("/calculate/salary-allocation", {"monthly_net_income": 80000, "needs_percent": 50, "wants_percent": 30, "savings_percent": 20}),
    ]
    for path, body in cases:
        r = client.post(f"/api/v1/learning{path}", json=body)
        assert r.status_code == 200, f"{path} failed: {r.text}"
        assert r.json()["success"] is True

    # Verify SWP depletion detection
    swp = client.post(
        "/api/v1/learning/calculate/swp",
        json={"initial_corpus": 100000, "monthly_withdrawal": 12000, "annual_return": 0, "years": 2},
    ).json()["data"]
    assert swp["is_depleted"] is True
    assert swp["depleted_month"] == 9
    assert swp["total_withdrawn"] == 100000.0

    # Verify Credit Card debt-trap detection
    cc = client.post(
        "/api/v1/learning/calculate/credit-card-interest",
        json={"outstanding_balance": 50000, "monthly_interest_rate": 3.5, "monthly_payment": 1000},
    ).json()["data"]
    assert cc["is_debt_trap"] is True


def test_rule_dependent_tools_and_unsupported_fy(client):
    # FY 2025-26 New Regime Sec 87A rebate up to 12L taxable (12.75L gross salaried -> 0 tax)
    tax_zero = client.post(
        "/api/v1/learning/calculate/income-tax",
        json={"financial_year": "2025-26", "regime": "new", "annual_gross_income": 1250000, "is_salaried": True},
    )
    assert tax_zero.status_code == 200
    assert tax_zero.json()["data"]["total_tax_payable"] == 0.0

    # Unsupported future FY returns 422 RULE_UNAVAILABLE without inventing slabs
    tax_bad = client.post(
        "/api/v1/learning/calculate/income-tax",
        json={"financial_year": "2029-30", "regime": "new", "annual_gross_income": 1200000},
    )
    assert tax_bad.status_code == 422
    assert tax_bad.json()["error"]["code"] == "RULE_UNAVAILABLE"

    # EPF valid vs unsupported FY
    epf_ok = client.post(
        "/api/v1/learning/calculate/epf",
        json={"financial_year": "2024-25", "monthly_basic_da": 30000, "years": 10},
    )
    assert epf_ok.status_code == 200
    assert epf_ok.json()["data"]["epf_interest_rate_percent"] == 8.25

    epf_bad = client.post(
        "/api/v1/learning/calculate/epf",
        json={"financial_year": "2035-36", "monthly_basic_da": 30000, "years": 10},
    )
    assert epf_bad.status_code == 422
    assert epf_bad.json()["error"]["code"] == "RULE_UNAVAILABLE"

    # Take-home salary valid
    th = client.post(
        "/api/v1/learning/calculate/take-home-salary",
        json={"financial_year": "2025-26", "regime": "new", "annual_ctc": 1200000},
    )
    assert th.status_code == 200
    assert th.json()["data"]["monthly_take_home"] > 0

    # Invalid tenure rejected
    bad_emi = client.post(
        "/api/v1/learning/calculate/emi",
        json={"principal": 500000, "annual_rate": 8.5, "months": 0, "rate_change": 0},
    )
    assert bad_emi.status_code == 422
    assert bad_emi.json()["error"]["code"] == "VALIDATION_ERROR"
