/** What-If Simulator (7 flows) and Financial Stress Test (/simulator). */

import { renderChart, SM_PALETTE } from "./charts.js";
import { escapeHtml, formatINR, formatPercent, t } from "./formatters.js";

const FLOW_DEFS = [
  {
    id: "start_20_vs_30",
    title: "1. Start at Age 20 vs 30",
    desc: "See how a 10-year head start multiplies long-term compounding.",
    fields: [
      { key: "monthly_sip", label: "Monthly SIP (₹)", default: 5000, min: 500, max: 200000, step: 500 },
      { key: "annual_return", label: "Assumed Return (%)", default: 12, min: 0, max: 25, step: 0.5 },
      { key: "retirement_age", label: "Retirement Age", default: 60, min: 40, max: 75, step: 1 },
    ],
  },
  {
    id: "inflation_comparison",
    title: "2. Inflation 4% vs 6% vs 8% vs Custom",
    desc: "Compare future cost and purchasing power erosion across inflation regimes.",
    fields: [
      { key: "current_amount", label: "Current Expense / Amount (₹)", default: 100000, min: 1000, max: 50000000, step: 1000 },
      { key: "years", label: "Years Ahead", default: 10, min: 1, max: 50, step: 1 },
      { key: "custom_rate", label: "Custom Inflation Rate (%)", default: 10, min: 0, max: 30, step: 0.5 },
    ],
  },
  {
    id: "income_growth_and_saving",
    title: "3. Salary Increase & Saving Plan",
    desc: "Model a salary hike, side income, and how much extra you save vs spend.",
    fields: [
      { key: "current_monthly_salary", label: "Current Monthly Salary (₹)", default: 60000, min: 5000, max: 2000000, step: 1000 },
      { key: "salary_increase_percent", label: "Salary Hike (%)", default: 12, min: 0, max: 100, step: 1 },
      { key: "additional_monthly_income", label: "Additional Monthly Income (₹)", default: 5000, min: 0, max: 500000, step: 500 },
      { key: "current_monthly_expenses", label: "Current Monthly Expenses (₹)", default: 35000, min: 0, max: 2000000, step: 1000 },
      { key: "save_extra_income_percent", label: "Save Share of Extra Income (%)", default: 60, min: 0, max: 100, step: 5 },
      { key: "years", label: "Projection Years", default: 5, min: 1, max: 30, step: 1 },
    ],
  },
  {
    id: "job_loss_runway",
    title: "4. Job Loss Emergency Runway",
    desc: "Calculate how many months your savings survive essential costs and EMIs.",
    fields: [
      { key: "monthly_essential_expenses", label: "Essential Expenses (₹/mo)", default: 30000, min: 0, max: 1000000, step: 1000 },
      { key: "monthly_emi", label: "Monthly EMIs (₹/mo)", default: 10000, min: 0, max: 1000000, step: 500 },
      { key: "emergency_savings", label: "Liquid Emergency Savings (₹)", default: 200000, min: 0, max: 50000000, step: 5000 },
      { key: "target_months", label: "Target Buffer (Months)", default: 6, min: 1, max: 24, step: 1 },
    ],
  },
  {
    id: "loan_rate_comparison",
    title: "5. Loan Rate Change Comparison",
    desc: "Compare original vs revised EMI, total interest, and monthly impact.",
    fields: [
      { key: "principal", label: "Loan Balance (₹)", default: 500000, min: 1000, max: 50000000, step: 5000 },
      { key: "annual_rate", label: "Original Rate (%)", default: 8.5, min: 0, max: 30, step: 0.1 },
      { key: "months", label: "Remaining Months", default: 60, min: 1, max: 360, step: 1 },
      { key: "rate_change", label: "Rate Change (% pts)", default: 0.25, min: -5, max: 10, step: 0.05 },
    ],
  },
  {
    id: "portfolio_drawdown",
    title: "6. Hypothetical Portfolio Drawdown",
    desc: "Test 10%, 20%, 30%, 50% and custom hypothetical market declines (no live quotes).",
    fields: [
      { key: "portfolio_value", label: "Entered Portfolio Value (₹)", default: 500000, min: 1000, max: 100000000, step: 5000 },
      { key: "custom_decline_percent", label: "Custom Decline (%)", default: 15, min: 0, max: 95, step: 1 },
    ],
  },
  {
    id: "fixed_vs_stepup_sip",
    title: "7. Fixed SIP vs Annual Step-Up SIP",
    desc: "Separate additional deposits from compounding growth over time.",
    fields: [
      { key: "monthly_investment", label: "Starting Monthly SIP (₹)", default: 10000, min: 500, max: 500000, step: 500 },
      { key: "step_up_percent", label: "Annual Step-Up (%)", default: 10, min: 0, max: 50, step: 1 },
      { key: "annual_return", label: "Assumed Return (%)", default: 12, min: 0, max: 30, step: 0.5 },
      { key: "years", label: "Duration (Years)", default: 10, min: 1, max: 40, step: 1 },
    ],
  },
];

export async function renderSimulatorView(container, ctx, routeInfo) {
  const { apiBase, apiFetch, navigate, notify, dict, signal } = ctx;
  let activeTab = routeInfo.query.get("tab") === "stress" ? "stress" : "flows";
  let selectedFlowId = FLOW_DEFS[0].id;
  const flowState = {};
  FLOW_DEFS.forEach((f) => {
    flowState[f.id] = Object.fromEntries(f.fields.map((x) => [x.key, x.default]));
  });

  const stressState = {
    scenario_event: "job_loss",
    monthly_income: 75000,
    essential_expenses: 32000,
    optional_expenses: 12000,
    monthly_emi: 15000,
    expenses_include_emi: false,
    liquid_savings: 220000,
    monthly_investment: 10000,
    duration_months: 6,
    shock_amount: 0,
    income_drop_percent: 100,
    expense_increase_percent: 15,
    emi_increase_amount: 2500,
  };

  let simResult = null;
  let stressResult = null;

  const render = () => {
    const flow = FLOW_DEFS.find((f) => f.id === selectedFlowId);
    const fValues = flowState[flow.id];

    container.innerHTML = `
      <div class="sm-learn-header">
        <div>
          <h1 class="sm-learn-title">${escapeHtml(t(dict, "simulator.title"))}</h1>
          <p class="sm-learn-subtitle">${escapeHtml(t(dict, "simulator.subtitle"))}</p>
        </div>
        <span class="sm-learn-badge sm-learn-badge-warn">${escapeHtml(t(dict, "simulator.disclaimer"))}</span>
      </div>

      <div class="sm-learn-subnav">
        <button class="sm-learn-tab ${activeTab === "flows" ? "is-active" : ""}" id="sm-sim-tab-flows">${escapeHtml(t(dict, "simulator.flows_tab"))}</button>
        <button class="sm-learn-tab ${activeTab === "stress" ? "is-active" : ""}" id="sm-sim-tab-stress">${escapeHtml(t(dict, "simulator.stress_tab"))}</button>
      </div>

      ${
        activeTab === "flows"
          ? `
        <div class="sm-learn-subnav">
          ${FLOW_DEFS.map(
            (fl) => `<button class="sm-learn-btn ${fl.id === selectedFlowId ? "sm-learn-btn-primary" : "sm-learn-btn-secondary"} sm-learn-btn-sm" data-flow="${fl.id}">${escapeHtml(fl.title)}</button>`
          ).join("")}
        </div>
        <div class="sm-learn-split">
          <div class="sm-learn-card">
            <h3 style="font-size:17px;margin-bottom:6px;">${escapeHtml(flow.title)}</h3>
            <p style="font-size:13px;color:var(--sm-muted);margin:0 0 14px;">${escapeHtml(flow.desc)}</p>
            <form id="sm-sim-form">
              ${flow.fields
                .map(
                  (fd) => `
                <div class="sm-learn-field">
                  <div class="sm-learn-label-row"><label>${escapeHtml(fd.label)}</label></div>
                  <input class="sm-learn-input sm-learn-num" type="number" data-sim-field="${fd.key}" value="${fValues[fd.key]}" min="${fd.min}" max="${fd.max}" step="${fd.step}" />
                  <input class="sm-learn-range" type="range" data-sim-slider="${fd.key}" value="${fValues[fd.key]}" min="${fd.min}" max="${fd.max}" step="${fd.step}" />
                </div>`
                )
                .join("")}
              <div style="display:flex;gap:8px;margin-top:12px;">
                <button type="submit" class="sm-learn-btn sm-learn-btn-primary" style="flex:1;">${escapeHtml(t(dict, "simulator.run_simulation"))}</button>
                <button type="button" id="sm-sim-reset" class="sm-learn-btn sm-learn-btn-ghost">${escapeHtml(t(dict, "common.reset"))}</button>
              </div>
            </form>
            <div style="margin-top:14px;padding-top:12px;border-top:1px solid var(--sm-border);">
              <label style="display:flex;gap:8px;font-size:12px;color:var(--sm-muted);margin-bottom:8px;">
                <input type="checkbox" id="sm-sim-consent" />
                <span>${escapeHtml(t(dict, "common.consent_label"))}</span>
              </label>
              <button type="button" id="sm-sim-save" class="sm-learn-btn sm-learn-btn-secondary sm-learn-btn-sm">${escapeHtml(t(dict, "common.save"))}</button>
            </div>
          </div>

          <div class="sm-learn-card">
            ${simResult ? renderSimResult(simResult) : `<p>Adjust sliders and run simulation.</p>`}
          </div>
        </div>
      `
          : `
        <div class="sm-learn-split">
          <div class="sm-learn-card">
            <h3 style="font-size:17px;margin-bottom:6px;">Can Your Finances Handle It?</h3>
            <p style="font-size:13px;color:var(--sm-muted);margin:0 0 14px;">Stress-test cash flow and emergency runway. Sensitive amounts stay local unless you explicitly consent to save.</p>
            <form id="sm-stress-form">
              <div class="sm-learn-field">
                <div class="sm-learn-label-row"><label>Shock Event</label></div>
                <select id="sm-st-event" class="sm-learn-select">
                  ${[
                    ["job_loss", "Job Loss / Income Pause"],
                    ["medical_expense", "Unexpected Medical Expense"],
                    ["rent_increase", "Rent Increase"],
                    ["salary_reduction", "Salary Reduction"],
                    ["inflation_spike", "Household Inflation Spike"],
                    ["rate_hike", "Loan Interest Rate Hike"],
                    ["family_emergency", "Family Emergency"],
                  ]
                    .map(([v, lbl]) => `<option value="${v}" ${stressState.scenario_event === v ? "selected" : ""}>${lbl}</option>`)
                    .join("")}
                </select>
              </div>
              ${[
                ["monthly_income", "Current Monthly Net Income (₹)", 0, 5000000, 1000],
                ["essential_expenses", "Monthly Essential Expenses (₹)", 0, 5000000, 1000],
                ["optional_expenses", "Monthly Optional Expenses (₹)", 0, 5000000, 500],
                ["monthly_emi", "Monthly Loan EMIs (₹)", 0, 5000000, 500],
                ["liquid_savings", "Liquid Emergency Savings (₹)", 0, 50000000, 5000],
                ["monthly_investment", "Monthly Investments (₹)", 0, 5000000, 500],
                ["duration_months", "Stress Duration (Months)", 1, 36, 1],
                ["shock_amount", "One-Time Emergency Cost (₹)", 0, 50000000, 5000],
              ]
                .map(
                  ([k, lbl, mn, mx, st]) => `
                <div class="sm-learn-field">
                  <div class="sm-learn-label-row"><label>${lbl}</label></div>
                  <input class="sm-learn-input sm-learn-num" type="number" data-st-field="${k}" value="${stressState[k]}" min="${mn}" max="${mx}" step="${st}" />
                </div>`
                )
                .join("")}
              <label style="display:flex;gap:8px;align-items:center;font-size:13px;margin-bottom:14px;">
                <input type="checkbox" id="sm-st-includes-emi" ${stressState.expenses_include_emi ? "checked" : ""} />
                <span>My essential expenses input above already includes EMI (prevent double counting)</span>
              </label>
              <button type="submit" class="sm-learn-btn sm-learn-btn-primary" style="width:100%;">${escapeHtml(t(dict, "simulator.run_stress"))}</button>
            </form>
          </div>
          <div class="sm-learn-card">
            ${stressResult ? renderStressResult(stressResult) : `<p>Run the stress test to inspect before/after cash flow and runway.</p>`}
          </div>
        </div>
      `
      }
    `;

    // Wire events
    container.querySelector("#sm-sim-tab-flows")?.addEventListener("click", async () => {
      activeTab = "flows";
      await runSim();
    });
    container.querySelector("#sm-sim-tab-stress")?.addEventListener("click", async () => {
      activeTab = "stress";
      await runStress();
    });
    container.querySelectorAll("[data-flow]").forEach((b) => {
      b.addEventListener("click", async () => {
        selectedFlowId = b.dataset.flow;
        await runSim();
      });
    });

    container.querySelectorAll("[data-sim-field]").forEach((inp) => {
      inp.addEventListener("input", (e) => {
        const k = e.target.dataset.simField;
        flowState[selectedFlowId][k] = Number(e.target.value);
        const sl = container.querySelector(`[data-sim-slider="${k}"]`);
        if (sl) sl.value = e.target.value;
      });
    });
    container.querySelectorAll("[data-sim-slider]").forEach((sl) => {
      sl.addEventListener("input", (e) => {
        const k = e.target.dataset.simSlider;
        flowState[selectedFlowId][k] = Number(e.target.value);
        const inp = container.querySelector(`[data-sim-field="${k}"]`);
        if (inp) inp.value = e.target.value;
      });
    });
    container.querySelector("#sm-sim-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      await runSim();
    });
    container.querySelector("#sm-sim-reset")?.addEventListener("click", async () => {
      const fl = FLOW_DEFS.find((x) => x.id === selectedFlowId);
      flowState[selectedFlowId] = Object.fromEntries(fl.fields.map((x) => [x.key, x.default]));
      await runSim();
    });
    container.querySelector("#sm-sim-save")?.addEventListener("click", async () => {
      if (!container.querySelector("#sm-sim-consent")?.checked) {
        notify(t(dict, "common.consent_required"), "warning");
        return;
      }
      if (!simResult) return;
      try {
        await apiFetch(`${apiBase.learning}/simulator/saved`, {
          method: "POST",
          signal,
          body: JSON.stringify({
            scenario_type: selectedFlowId,
            title: flow.title,
            headline_amount: Number(simResult.cost_of_delay || simResult.final_value || simResult.new_emi || 0),
            inputs_json: flowState[selectedFlowId],
            outputs_json: simResult,
            consent_granted: true,
          }),
        });
        notify("Scenario saved.", "success");
      } catch (err) {
        notify(err.message || "Sign in required to save scenarios.", "error");
      }
    });

    container.querySelector("#sm-st-event")?.addEventListener("change", (e) => {
      stressState.scenario_event = e.target.value;
    });
    container.querySelector("#sm-st-includes-emi")?.addEventListener("change", (e) => {
      stressState.expenses_include_emi = e.target.checked;
    });
    container.querySelectorAll("[data-st-field]").forEach((inp) => {
      inp.addEventListener("input", (e) => {
        stressState[e.target.dataset.stField] = Number(e.target.value);
      });
    });
    container.querySelector("#sm-stress-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      await runStress();
    });
    container.querySelectorAll("[data-open-lesson]").forEach((btn) => {
      btn.addEventListener("click", () => navigate(`/learn/${btn.dataset.openLesson}`));
    });

    if (activeTab === "flows" && simResult) drawSimChart(simResult);
    if (activeTab === "stress" && stressResult) drawStressChart(stressResult);
  };

  const runSim = async () => {
    try {
      const res = await apiFetch(`${apiBase.learning}/simulate`, {
        method: "POST",
        signal,
        body: JSON.stringify({ flow_type: selectedFlowId, params: flowState[selectedFlowId] }),
      });
      simResult = res.data;
    } catch (err) {
      notify(err.message || "Simulation error.", "error");
    }
    render();
  };

  const runStress = async () => {
    try {
      const res = await apiFetch(`${apiBase.learning}/stress-test`, {
        method: "POST",
        signal,
        body: JSON.stringify(stressState),
      });
      stressResult = res.data;
    } catch (err) {
      notify(err.message || "Stress test error.", "error");
    }
    render();
  };

  if (activeTab === "stress") {
    await runStress();
  } else {
    await runSim();
  }
}

function renderSimResult(res) {
  let summaryHtml = "";
  if (res.flow_type === "start_20_vs_30") {
    summaryHtml = `
      <div class="sm-learn-kpi-grid">
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">${escapeHtml(res.scenario_a.label)}</div><div class="sm-learn-kpi-value is-positive">${formatINR(res.scenario_a.final_value)}</div></div>
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">${escapeHtml(res.scenario_b.label)}</div><div class="sm-learn-kpi-value">${formatINR(res.scenario_b.final_value)}</div></div>
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Cost of 10-Yr Delay</div><div class="sm-learn-kpi-value is-negative">${formatINR(res.cost_of_delay)}</div></div>
      </div>`;
  } else if (res.scenarios) {
    summaryHtml = `
      <div class="sm-learn-table-wrap">
        <table class="sm-learn-table">
          <thead><tr>${Object.keys(res.scenarios[0]).map((k) => `<th>${escapeHtml(k.replace(/_/g, " "))}</th>`).join("")}</tr></thead>
          <tbody>
            ${res.scenarios
              .map(
                (row) => `<tr>${Object.entries(row)
                  .map(([k, v]) => `<td>${escapeHtml(typeof v === "number" && !k.includes("rate") && !k.includes("percent") ? formatINR(v) : v ?? "—")}</td>`)
                  .join("")}</tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>`;
  } else if (res.flow_type === "fixed_vs_stepup_sip") {
    summaryHtml = `
      <div class="sm-learn-kpi-grid">
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Fixed SIP Value</div><div class="sm-learn-kpi-value">${formatINR(res.fixed_sip.maturity_value)}</div></div>
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Step-Up SIP Value</div><div class="sm-learn-kpi-value is-positive">${formatINR(res.step_up_sip.maturity_value)}</div></div>
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Extra Deposits</div><div class="sm-learn-kpi-value">${formatINR(res.step_up_sip.extra_deposits)}</div></div>
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Extra Growth</div><div class="sm-learn-kpi-value is-positive">${formatINR(res.step_up_sip.extra_growth)}</div></div>
      </div>`;
  } else if (res.flow_type === "loan_rate_comparison") {
    summaryHtml = `
      <div class="sm-learn-kpi-grid">
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Original EMI</div><div class="sm-learn-kpi-value">${formatINR(res.previous_emi)}</div></div>
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Revised EMI</div><div class="sm-learn-kpi-value">${formatINR(res.new_emi)}</div></div>
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Monthly Difference</div><div class="sm-learn-kpi-value">${formatINR(res.monthly_difference)}</div></div>
      </div>`;
  } else if (res.flow_type === "job_loss_runway") {
    summaryHtml = `
      <div class="sm-learn-kpi-grid">
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Monthly Burn</div><div class="sm-learn-kpi-value">${formatINR(res.monthly_burn)}</div></div>
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Emergency Runway</div><div class="sm-learn-kpi-value">${res.runway_months !== null ? `${res.runway_months} months` : "No Burn"}</div></div>
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Target Shortfall</div><div class="sm-learn-kpi-value">${formatINR(res.shortfall_for_target)}</div></div>
      </div>`;
  } else {
    summaryHtml = `
      <div class="sm-learn-kpi-grid">
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">New Monthly Income</div><div class="sm-learn-kpi-value">${formatINR(res.new_monthly_income)}</div></div>
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Extra Monthly Saving</div><div class="sm-learn-kpi-value is-positive">${formatINR(res.extra_monthly_saving_planned)}</div></div>
        <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Projected Corpus</div><div class="sm-learn-kpi-value is-positive">${formatINR(res.projected_corpus_from_extra_saving)}</div></div>
      </div>`;
  }

  return `
    <h3 style="font-size:17px;margin-bottom:12px;">Simulation Comparison</h3>
    ${summaryHtml}
    <div class="sm-learn-chart-box"><canvas id="sm-sim-chart"></canvas></div>
    ${
      res.assumptions?.length
        ? `<ul style="margin:12px 0 0 18px;font-size:13px;color:var(--sm-muted);">${res.assumptions.map((a) => `<li>${escapeHtml(a)}</li>`).join("")}</ul>`
        : ""
    }
  `;
}

function renderStressResult(res) {
  const badgeClass =
    res.status === "resilient"
      ? "sm-learn-badge-lime"
      : res.status === "at_risk"
      ? "sm-learn-badge-warn"
      : "sm-learn-badge-danger";
  return `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
      <h3 style="font-size:17px;">Stress Test Outcome</h3>
      <span class="sm-learn-badge ${badgeClass}">${escapeHtml(res.status.toUpperCase())}</span>
    </div>
    <div class="sm-learn-kpi-grid">
      <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Net Cash Flow Before</div><div class="sm-learn-kpi-value">${formatINR(res.before_cash_flow.net_monthly_cashflow)}</div></div>
      <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Essentials-Only Net After</div><div class="sm-learn-kpi-value ${res.after_cash_flow.net_cashflow_essentials_only < 0 ? "is-negative" : "is-positive"}">${formatINR(res.after_cash_flow.net_cashflow_essentials_only)}</div></div>
      <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Emergency Runway</div><div class="sm-learn-kpi-value">${res.is_zero_essential_spending ? "Zero Essential Outflow" : res.emergency_runway_months !== null ? `${res.emergency_runway_months} mos` : "Cash Flow Positive"}</div></div>
      <div class="sm-learn-kpi"><div class="sm-learn-kpi-label">Estimated Shortfall</div><div class="sm-learn-kpi-value ${res.estimated_shortfall > 0 ? "is-negative" : ""}">${formatINR(res.estimated_shortfall)}</div></div>
    </div>
    <div class="sm-learn-banner">${escapeHtml(res.disclaimer)}</div>
    <div class="sm-learn-chart-box"><canvas id="sm-stress-chart"></canvas></div>
    <h4 style="margin:14px 0 6px;">Educational Suggestions</h4>
    <ul style="margin:0 0 12px 18px;font-size:13px;color:var(--sm-muted);">
      ${res.educational_suggestions.map((s) => `<li>${escapeHtml(s)}</li>`).join("")}
    </ul>
    <div style="display:flex;gap:8px;flex-wrap:wrap;">
      ${res.recommended_lessons.map((l) => `<button class="sm-learn-btn sm-learn-btn-secondary sm-learn-btn-sm" data-open-lesson="${escapeHtml(l.topic_id)}">Read: ${escapeHtml(l.slug.replace(/-/g, " "))}</button>`).join("")}
    </div>
  `;
}

function drawSimChart(res) {
  const cd = res.chart_data;
  if (!cd) return;
  if (cd.fixed_value && cd.step_up_value) {
    renderChart("sm-sim-chart", {
      type: "line",
      data: {
        labels: cd.labels,
        datasets: [
          { label: "Fixed SIP", data: cd.fixed_value, borderColor: SM_PALETTE.muted, tension: 0.25 },
          { label: "Step-Up SIP", data: cd.step_up_value, borderColor: SM_PALETTE.primaryGreen, tension: 0.25 },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false },
    });
  } else if (cd.remaining_savings) {
    renderChart("sm-sim-chart", {
      type: "line",
      data: {
        labels: cd.labels,
        datasets: [{ label: "Remaining Savings", data: cd.remaining_savings, borderColor: SM_PALETTE.primaryGreen, fill: true, backgroundColor: "rgba(19,118,94,0.12)" }],
      },
      options: { responsive: true, maintainAspectRatio: false },
    });
  } else if (cd.future_cost && cd.purchasing_power) {
    renderChart("sm-sim-chart", {
      type: "bar",
      data: {
        labels: cd.labels,
        datasets: [
          { label: "Future Cost", data: cd.future_cost, backgroundColor: SM_PALETTE.negative, borderRadius: 6 },
          { label: "Purchasing Power", data: cd.purchasing_power, backgroundColor: SM_PALETTE.primaryGreen, borderRadius: 6 },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false },
    });
  } else if (cd.remaining_value && cd.hypothetical_loss) {
    renderChart("sm-sim-chart", {
      type: "bar",
      data: {
        labels: cd.labels,
        datasets: [
          { label: "Remaining Value", data: cd.remaining_value, backgroundColor: SM_PALETTE.primaryGreen, borderRadius: 6 },
          { label: "Hypothetical Loss", data: cd.hypothetical_loss, backgroundColor: SM_PALETTE.negative, borderRadius: 6 },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false },
    });
  } else if (cd.final_value) {
    renderChart("sm-sim-chart", {
      type: "bar",
      data: {
        labels: cd.labels,
        datasets: [
          { label: "Total Invested", data: cd.total_invested, backgroundColor: SM_PALETTE.darkGreen, borderRadius: 6 },
          { label: "Wealth Gained", data: cd.wealth_gained, backgroundColor: SM_PALETTE.primaryGreen, borderRadius: 6 },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false },
    });
  } else if (cd.values) {
    renderChart("sm-sim-chart", {
      type: "bar",
      data: {
        labels: cd.labels,
        datasets: [{ label: "Monthly (₹)", data: cd.values, backgroundColor: SM_PALETTE.primaryGreen, borderRadius: 6 }],
      },
      options: { responsive: true, maintainAspectRatio: false },
    });
  }
}

function drawStressChart(res) {
  const cd = res.chart_data;
  if (!cd) return;
  renderChart("sm-stress-chart", {
    type: "bar",
    data: {
      labels: cd.labels,
      datasets: [
        {
          label: "Rupees (₹)",
          data: cd.values,
          backgroundColor: [SM_PALETTE.darkGreen, SM_PALETTE.warning, SM_PALETTE.muted, SM_PALETTE.negative, SM_PALETTE.primaryGreen],
          borderRadius: 6,
        },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } },
  });
}
