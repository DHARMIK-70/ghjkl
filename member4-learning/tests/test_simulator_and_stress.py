"""Tests for all 7 What-If Simulator flows and Financial Stress Test."""


def test_all_seven_simulator_flows(client):
    flows = [
        ("start_20_vs_30", {"monthly_sip": 5000, "annual_return": 12, "retirement_age": 60}),
        ("inflation_comparison", {"current_amount": 100000, "years": 10, "custom_rate": 9}),
        ("income_growth_and_saving", {"current_monthly_salary": 60000, "salary_increase_percent": 15, "years": 5}),
        ("job_loss_runway", {"monthly_essential_expenses": 30000, "monthly_emi": 10000, "emergency_savings": 240000}),
        ("loan_rate_comparison", {"principal": 500000, "annual_rate": 8.5, "months": 60, "rate_change": 0.25}),
        ("portfolio_drawdown", {"portfolio_value": 500000, "custom_decline_percent": 25}),
        ("fixed_vs_stepup_sip", {"monthly_investment": 10000, "step_up_percent": 10, "annual_return": 12, "years": 10}),
    ]
    for flow_type, params in flows:
        resp = client.post(
            "/api/v1/learning/simulate",
            json={"flow_type": flow_type, "params": params},
        )
        assert resp.status_code == 200, f"{flow_type} failed: {resp.text}"
        data = resp.json()["data"]
        assert data["flow_type"] == flow_type

    # Verify portfolio drawdown 50% requires +100% recovery
    dd = client.post(
        "/api/v1/learning/simulate",
        json={"flow_type": "portfolio_drawdown", "params": {"portfolio_value": 100000, "custom_decline_percent": 15}},
    ).json()["data"]
    fifty = next(s for s in dd["scenarios"] if s["decline_percent"] == 50.0)
    assert fifty["remaining_value"] == 50000.0
    assert fifty["gain_needed_to_recover_percent"] == 100.0


def test_stress_test_emi_no_double_count_and_zero_spending(client):
    # Case A: expenses_include_emi=False -> essential + emi = 30k + 15k = 45k
    r1 = client.post(
        "/api/v1/learning/stress-test",
        json={
            "scenario_event": "job_loss",
            "monthly_income": 70000,
            "essential_expenses": 30000,
            "optional_expenses": 10000,
            "monthly_emi": 15000,
            "expenses_include_emi": False,
            "liquid_savings": 180000,
            "duration_months": 6,
            "income_drop_percent": 100,
        },
    ).json()["data"]
    assert r1["before_cash_flow"]["essential_and_emi"] == 45000.0
    assert r1["emergency_runway_months"] == 4.0
    assert r1["estimated_shortfall"] == 90000.0
    assert "NOT a credit score" in r1["disclaimer"]

    # Case B: expenses_include_emi=True -> essential already includes 15k EMI, so total remains 30k
    r2 = client.post(
        "/api/v1/learning/stress-test",
        json={
            "scenario_event": "job_loss",
            "monthly_income": 70000,
            "essential_expenses": 30000,
            "optional_expenses": 10000,
            "monthly_emi": 15000,
            "expenses_include_emi": True,
            "liquid_savings": 180000,
            "duration_months": 6,
            "income_drop_percent": 100,
        },
    ).json()["data"]
    assert r2["before_cash_flow"]["essential_and_emi"] == 30000.0
    assert r2["emergency_runway_months"] == 6.0

    # Case C: Zero essential spending avoids division-by-zero / infinite charts
    r3 = client.post(
        "/api/v1/learning/stress-test",
        json={
            "scenario_event": "job_loss",
            "monthly_income": 50000,
            "essential_expenses": 0,
            "optional_expenses": 0,
            "monthly_emi": 0,
            "expenses_include_emi": False,
            "liquid_savings": 50000,
            "duration_months": 6,
        },
    )
    assert r3.status_code == 200
    d3 = r3.json()["data"]
    assert d3["is_zero_essential_spending"] is True
    assert d3["emergency_runway_months"] is None
