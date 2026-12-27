/** Calculator Center view (/calculators and /calculators/:type). */

import { CALCULATOR_DEFS } from "./calculator_defs.js";
import { renderChart, SM_PALETTE } from "./charts.js";
import { downloadCSV, escapeHtml, formatINR, formatIndianNumber, formatISTDate, formatPercent, t } from "./formatters.js";

const RECENT_KEY = "sm_learn_recent_calculators";

function getRecentSlugs() {
  try {
    return JSON.parse(localStorage.getItem(RECENT_KEY) || "[]");
  } catch {
    return [];
  }
}

function recordRecentSlug(slug) {
  try {
    const prev = getRecentSlugs().filter((s) => s !== slug);
    prev.unshift(slug);
    localStorage.setItem(RECENT_KEY, JSON.stringify(prev.slice(0, 6)));
  } catch {
    // Ignore storage errors
  }
}

function formatKpi(val, fmt) {
  if (val === null || val === undefined) return "—";
  if (fmt === "inr") return formatINR(val);
  if (fmt === "inr_diff") {
    const num = Number(val);
    return (num > 0 ? "+" : "") + formatINR(num);
  }
  if (fmt === "percent") return formatPercent(val);
  return formatIndianNumber(val, 0);
}

export async function renderCalculatorsView(container, ctx, routeInfo) {
  const { apiBase, apiFetch, navigate, notify, dict, signal } = ctx;
  const activeSlug = routeInfo.param || null;

  if (activeSlug) {
    const def = CALCULATOR_DEFS.find((c) => c.slug === activeSlug);
    if (!def) {
      container.innerHTML = `
        <div class="sm-learn-card">
          <h3>Calculator not found</h3>
          <p class="sm-learn-subtitle">No calculator matches '${escapeHtml(activeSlug)}'.</p>
          <button class="sm-learn-btn sm-learn-btn-primary" id="sm-calc-back-list">Browse All 27 Calculators</button>
        </div>`;
      container.querySelector("#sm-calc-back-list")?.addEventListener("click", () => navigate("/calculators"));
      return;
    }
    recordRecentSlug(def.slug);
    await renderSingleCalculator(container, ctx, def, routeInfo.query);
    return;
  }

  let searchTerm = "";
  let selectedCategory = "all";
  let showOnlySaved = false;
  let savedList = [];

  const renderCatalog = () => {
    const recentSlugs = getRecentSlugs();
    const filtered = CALCULATOR_DEFS.filter((c) => {
      if (selectedCategory !== "all" && c.category !== selectedCategory) return false;
      if (searchTerm) {
        const q = searchTerm.toLowerCase();
        return (
          c.title.toLowerCase().includes(q) ||
          c.description.toLowerCase().includes(q) ||
          c.slug.includes(q) ||
          c.category.includes(q)
        );
      }
      return true;
    });

    const popularList = CALCULATOR_DEFS.filter((c) => c.popular);

    container.innerHTML = `
      <div class="sm-learn-header">
        <div>
          <h1 class="sm-learn-title">${escapeHtml(t(dict, "calculators.title"))}</h1>
          <p class="sm-learn-subtitle">${escapeHtml(t(dict, "calculators.subtitle"))}</p>
        </div>
        <div class="sm-learn-badge sm-learn-badge-lime">27 Deterministic Tools</div>
      </div>

      <div class="sm-learn-card" style="margin-bottom:20px;">
        <div class="sm-learn-grid sm-learn-grid-2" style="align-items:center;">
          <input id="sm-calc-search" class="sm-learn-input" type="search" value="${escapeHtml(searchTerm)}" placeholder="${escapeHtml(t(dict, "calculators.search_placeholder"))}" aria-label="Search calculators" />
          <div style="display:flex;flex-wrap:wrap;gap:8px;justify-content:flex-end;">
            ${["all", "investments", "banking_borrowing", "personal_finance", "rule_dependent"]
              .map(
                (cat) => `
              <button class="sm-learn-tab ${!showOnlySaved && selectedCategory === cat ? "is-active" : ""}" data-cat="${cat}">
                ${escapeHtml(cat === "all" ? t(dict, "common.all") : t(dict, `calculators.${cat}`))}
              </button>`
              )
              .join("")}
            <button class="sm-learn-tab ${showOnlySaved ? "is-active" : ""}" id="sm-calc-saved-tab">${escapeHtml(t(dict, "calculators.saved"))}</button>
          </div>
        </div>
      </div>

      ${
        showOnlySaved
          ? renderSavedSection(savedList)
          : `
        ${
          !searchTerm && selectedCategory === "all"
            ? `
          <div style="margin-bottom:20px;">
            <h3 style="margin-bottom:10px;font-size:15px;">${escapeHtml(t(dict, "calculators.popular"))}</h3>
            <div class="sm-learn-grid sm-learn-grid-4">
              ${popularList.slice(0, 8).map(renderCalcCard).join("")}
            </div>
          </div>
          ${
            recentSlugs.length
              ? `<div style="margin-bottom:20px;">
                   <h3 style="margin-bottom:10px;font-size:15px;">${escapeHtml(t(dict, "calculators.recent"))}</h3>
                   <div style="display:flex;flex-wrap:wrap;gap:8px;">
                     ${recentSlugs
                       .map((slug) => {
                         const item = CALCULATOR_DEFS.find((x) => x.slug === slug);
                         return item
                           ? `<button class="sm-learn-btn sm-learn-btn-secondary sm-learn-btn-sm" data-open-calc="${item.slug}">${escapeHtml(item.title)}</button>`
                           : "";
                       })
                       .join("")}
                   </div>
                 </div>`
              : ""
          }`
            : ""
        }
        <h3 style="margin-bottom:10px;font-size:15px;">All Matching Calculators (${filtered.length})</h3>
        ${
          filtered.length
            ? `<div class="sm-learn-grid sm-learn-grid-3">${filtered.map(renderCalcCard).join("")}</div>`
            : `<div class="sm-learn-card">${escapeHtml(t(dict, "common.empty"))}</div>`
        }
      `
      }
    `;

    container.querySelector("#sm-calc-search")?.addEventListener("input", (e) => {
      searchTerm = e.target.value;
      showOnlySaved = false;
      renderCatalog();
    });
    container.querySelectorAll("[data-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectedCategory = btn.dataset.cat;
        showOnlySaved = false;
        renderCatalog();
      });
    });
    container.querySelector("#sm-calc-saved-tab")?.addEventListener("click", async () => {
      showOnlySaved = true;
      try {
        const res = await apiFetch(`${apiBase.learning}/calculators/saved`, { signal });
        savedList = res.data?.saved_calculations || [];
      } catch (err) {
        savedList = [];
        notify(err.message || "Sign in to view saved calculations.", "info");
      }
      renderCatalog();
    });
    container.querySelectorAll("[data-open-calc]").forEach((el) => {
      el.addEventListener("click", () => navigate(`/calculators/${el.dataset.openCalc}`));
    });
    container.querySelectorAll("[data-delete-saved]").forEach((el) => {
      el.addEventListener("click", async () => {
        try {
          await apiFetch(`${apiBase.learning}/calculators/saved/${el.dataset.deleteSaved}`, { method: "DELETE", signal });
          savedList = savedList.filter((item) => String(item.id) !== String(el.dataset.deleteSaved));
          notify("Saved calculation removed.", "success");
          renderCatalog();
        } catch (err) {
          notify(err.message || "Could not delete saved item.", "error");
        }
      });
    });
  };

  renderCatalog();
}

function renderCalcCard(c) {
  const catLabel = c.category.replace("_", " ");
  return `
    <div class="sm-learn-catalog-card" data-open-calc="${c.slug}" role="button" tabindex="0">
      <div>
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px;">
          <span class="sm-learn-badge">${escapeHtml(catLabel)}</span>
          ${c.popular ? `<span class="sm-learn-badge sm-learn-badge-lime">Popular</span>` : ""}
        </div>
        <h4 style="font-size:16px;margin-bottom:6px;">${escapeHtml(c.title)}</h4>
        <p style="font-size:13px;color:var(--sm-muted);margin:0;line-height:1.45;">${escapeHtml(c.description)}</p>
      </div>
      <div style="font-size:12px;font-weight:600;color:var(--sm-primary);">Open Tool →</div>
    </div>
  `;
}

function renderSavedSection(items) {
  if (!items.length) {
    return `<div class="sm-learn-card">No saved calculations yet. Run any calculator and save with consent.</div>`;
  }
  return `
    <div class="sm-learn-grid sm-learn-grid-2">
      ${items
        .map(
          (item) => `
        <div class="sm-learn-card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <span class="sm-learn-badge">${escapeHtml(item.calculator_type)}</span>
            <span style="font-size:12px;color:var(--sm-muted);">${escapeHtml(formatISTDate(item.created_at))}</span>
          </div>
          <h4 style="margin-top:8px;">${escapeHtml(item.title)}</h4>
          <p class="sm-learn-num" style="margin:6px 0;font-weight:700;color:var(--sm-primary);">${formatINR(item.primary_amount)}</p>
          <div style="display:flex;gap:8px;margin-top:10px;">
            <button class="sm-learn-btn sm-learn-btn-secondary sm-learn-btn-sm" data-open-calc="${escapeHtml(item.calculator_type)}">Open Calculator</button>
            <button class="sm-learn-btn sm-learn-btn-ghost sm-learn-btn-sm" data-delete-saved="${item.id}">Delete</button>
          </div>
        </div>`
        )
        .join("")}
    </div>
  `;
}

async function renderSingleCalculator(container, ctx, def, query) {
  const { apiBase, apiFetch, navigate, notify, dict, signal } = ctx;
  const state = {};
  def.fields.forEach((f) => {
    state[f.key] = f.default;
  });

  // Query param pre-fill for shared EMI scenario: /calculators/emi?rate=8.5&change=0.25
  if (def.slug === "emi") {
    if (query.has("rate") && !Number.isNaN(Number(query.get("rate")))) {
      state.annual_rate = Math.max(0, Math.min(40, Number(query.get("rate"))));
    }
    if (query.has("change") && !Number.isNaN(Number(query.get("change")))) {
      state.rate_change = Math.max(-10, Math.min(10, Number(query.get("change"))));
    }
  }

  let latestResult = null;
  let comparisonSnapshot = null;
  let latestError = null;
  let isLoading = false;

  const validateFields = () => {
    const errors = {};
    for (const f of def.fields) {
      if (f.type === "number") {
        const val = Number(state[f.key]);
        if (Number.isNaN(val) || val < f.min || val > f.max) {
          errors[f.key] = `Must be between ${f.min} and ${f.max}.`;
        }
      }
    }
    if (def.slug === "salary-allocation") {
      const sum = Number(state.needs_percent) + Number(state.wants_percent) + Number(state.savings_percent);
      if (Math.abs(sum - 100) > 0.01) {
        errors.savings_percent = `Needs + Wants + Savings must equal 100% (currently ${sum}%).`;
      }
    }
    return errors;
  };

  const renderWorkbench = () => {
    const errors = validateFields();
    container.innerHTML = `
      <div style="margin-bottom:14px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;">
        <button class="sm-learn-btn sm-learn-btn-ghost sm-learn-btn-sm" id="sm-calc-back">← All 27 Calculators</button>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          ${def.lessonSlug ? `<button class="sm-learn-btn sm-learn-btn-secondary sm-learn-btn-sm" id="sm-calc-lesson">${escapeHtml(t(dict, "calculators.lesson_link"))}</button>` : ""}
          <button class="sm-learn-btn sm-learn-btn-ghost sm-learn-btn-sm" id="sm-calc-ai">${escapeHtml(t(dict, "common.ask_ai"))}</button>
        </div>
      </div>

      <div class="sm-learn-header" style="margin-bottom:16px;">
        <div>
          <h1 class="sm-learn-title">${escapeHtml(def.title)}</h1>
          <p class="sm-learn-subtitle">${escapeHtml(def.description)}</p>
        </div>
        <span class="sm-learn-badge">${escapeHtml(def.category.replace("_", " "))}</span>
      </div>

      <div class="sm-learn-split">
        <div class="sm-learn-card">
          <h3 style="font-size:16px;margin-bottom:14px;">Inputs & Assumptions</h3>
          <form id="sm-calc-form">
            ${def.fields
              .map(
                (f) => `
              <div class="sm-learn-field">
                <div class="sm-learn-label-row">
                  <label for="sm-f-${f.key}">${escapeHtml(f.label)}</label>
                  ${f.unit ? `<span class="sm-learn-unit">${escapeHtml(f.unit)}</span>` : ""}
                </div>
                ${
                  f.type === "select"
                    ? `<select id="sm-f-${f.key}" data-field="${f.key}" class="sm-learn-select">
                        ${f.options
                          .map(
                            (o) => `<option value="${escapeHtml(o.value)}" ${String(state[f.key]) === String(o.value) ? "selected" : ""}>${escapeHtml(o.label)}</option>`
                          )
                          .join("")}
                      </select>`
                    : `<input id="sm-f-${f.key}" data-field="${f.key}" class="sm-learn-input sm-learn-num" type="${f.type}" value="${escapeHtml(state[f.key])}" ${f.min !== undefined ? `min="${f.min}"` : ""} ${f.max !== undefined ? `max="${f.max}"` : ""} ${f.step !== undefined ? `step="${f.step}"` : ""} />`
                }
                ${
                  f.slider
                    ? `<input data-slider="${f.key}" class="sm-learn-range" type="range" value="${escapeHtml(state[f.key])}" min="${f.min}" max="${f.max}" step="${f.step}" aria-label="${escapeHtml(f.label)} slider" />`
                    : ""
                }
                ${errors[f.key] ? `<div class="sm-learn-error-text">${escapeHtml(errors[f.key])}</div>` : ""}
              </div>`
              )
              .join("")}

            <div style="display:flex;gap:10px;margin-top:16px;">
              <button type="submit" class="sm-learn-btn sm-learn-btn-primary" style="flex:1;" ${isLoading ? "disabled" : ""}>
                ${escapeHtml(isLoading ? t(dict, "common.loading") : t(dict, "common.calculate"))}
              </button>
              <button type="button" id="sm-calc-reset" class="sm-learn-btn sm-learn-btn-ghost">${escapeHtml(t(dict, "common.reset"))}</button>
            </div>
          </form>

          <div style="margin-top:18px;padding-top:14px;border-top:1px solid var(--sm-border);">
            <label style="display:flex;gap:8px;align-items:flex-start;font-size:12px;color:var(--sm-muted);margin-bottom:10px;cursor:pointer;">
              <input type="checkbox" id="sm-calc-consent" />
              <span>${escapeHtml(t(dict, "common.consent_label"))}</span>
            </label>
            <div style="display:flex;gap:8px;flex-wrap:wrap;">
              <button type="button" id="sm-calc-save" class="sm-learn-btn sm-learn-btn-secondary sm-learn-btn-sm">${escapeHtml(t(dict, "common.save"))}</button>
              <button type="button" id="sm-calc-pin-compare" class="sm-learn-btn sm-learn-btn-ghost sm-learn-btn-sm">Pin for Comparison</button>
              <button type="button" id="sm-calc-export" class="sm-learn-btn sm-learn-btn-ghost sm-learn-btn-sm">${escapeHtml(t(dict, "common.export_csv"))}</button>
            </div>
          </div>
        </div>

        <div style="display:flex;flex-direction:column;gap:16px;">
          ${latestError ? `<div class="sm-learn-banner sm-learn-banner-error"><strong>Rule / Validation Notice:</strong> ${escapeHtml(latestError)}</div>` : ""}
          ${isLoading ? `<div class="sm-learn-skeleton"></div>` : ""}
          ${
            latestResult
              ? `
            <div class="sm-learn-card">
              <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;flex-wrap:wrap;gap:8px;">
                <h3 style="font-size:17px;">Calculation Breakdown</h3>
                <span class="sm-learn-badge sm-learn-badge-lime">Authoritative Python Math</span>
              </div>
              <div class="sm-learn-kpi-grid">
                ${def.kpis
                  .map(
                    (k) => `
                  <div class="sm-learn-kpi">
                    <div class="sm-learn-kpi-label">${escapeHtml(k.label)}</div>
                    <div class="sm-learn-kpi-value">${escapeHtml(formatKpi(latestResult[k.key], k.format))}</div>
                  </div>`
                  )
                  .join("")}
              </div>
              ${latestResult.warning ? `<div class="sm-learn-banner sm-learn-banner-warn">${escapeHtml(latestResult.warning)}</div>` : ""}
              ${
                latestResult.rule_reference
                  ? `<div class="sm-learn-banner"><strong>Rule Source:</strong> ${escapeHtml(latestResult.rule_reference)} (Effective ${escapeHtml(latestResult.effective_from || "")})</div>`
                  : ""
              }
              <div class="sm-learn-grid sm-learn-grid-2">
                <div class="sm-learn-chart-box"><canvas id="sm-calc-chart-1"></canvas></div>
                <div class="sm-learn-chart-box"><canvas id="sm-calc-chart-2"></canvas></div>
              </div>
            </div>
            ${
              comparisonSnapshot
                ? `<div class="sm-learn-card">
                    <h4 style="margin-bottom:8px;">Side-by-Side Scenario Comparison</h4>
                    <div class="sm-learn-table-wrap">
                      <table class="sm-learn-table">
                        <thead><tr><th>Metric</th><th>Pinned Baseline</th><th>Current Result</th></tr></thead>
                        <tbody>
                          ${def.kpis
                            .map(
                              (k) => `<tr>
                                <td>${escapeHtml(k.label)}</td>
                                <td>${escapeHtml(formatKpi(comparisonSnapshot[k.key], k.format))}</td>
                                <td><strong>${escapeHtml(formatKpi(latestResult[k.key], k.format))}</strong></td>
                              </tr>`
                            )
                            .join("")}
                        </tbody>
                      </table>
                    </div>
                  </div>`
                : ""
            }
            ${renderBreakdownTable(latestResult)}
          `
              : ""
          }

          <div class="sm-learn-card">
            <h4 style="margin-bottom:8px;">${escapeHtml(t(dict, "calculators.formula"))} & ${escapeHtml(t(dict, "calculators.worked_example"))}</h4>
            <p style="font-size:13px;color:var(--sm-muted);margin:0 0 8px;"><strong>Formula:</strong> ${escapeHtml(latestResult?.formula || "Deterministic formula executed on backend.")}</p>
            <p style="font-size:13px;margin:0 0 10px;"><strong>Worked Example:</strong> ${escapeHtml(def.workedExample)}</p>
            ${
              latestResult?.assumptions?.length
                ? `<div style="margin-bottom:10px;">
                    <strong style="font-size:13px;">${escapeHtml(t(dict, "calculators.assumptions"))}:</strong>
                    <ul style="margin:6px 0 0 18px;font-size:13px;color:var(--sm-muted);">
                      ${latestResult.assumptions.map((a) => `<li>${escapeHtml(a)}</li>`).join("")}
                    </ul>
                  </div>`
                : ""
            }
            <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:10px;">
              <strong style="font-size:12px;">${escapeHtml(t(dict, "calculators.glossary"))}:</strong>
              ${def.glossary
                .map(
                  (g) => `<button type="button" class="sm-learn-btn sm-learn-btn-ghost sm-learn-btn-sm" data-glossary="${escapeHtml(g)}">${escapeHtml(g.replace(/_/g, " "))}</button>`
                )
                .join("")}
            </div>
            ${
              def.faqs?.length
                ? `<div style="margin-top:12px;padding-top:10px;border-top:1px solid var(--sm-border);">
                    <strong style="font-size:13px;">${escapeHtml(t(dict, "calculators.faqs"))}</strong>
                    ${def.faqs
                      .map(
                        (fq) => `<p style="font-size:13px;margin:6px 0 0;"><strong>Q:</strong> ${escapeHtml(fq.q)}<br/><span style="color:var(--sm-muted);">${escapeHtml(fq.a)}</span></p>`
                      )
                      .join("")}
                  </div>`
                : ""
            }
          </div>
        </div>
      </div>
    `;

    // Wire events
    container.querySelector("#sm-calc-back")?.addEventListener("click", () => navigate("/calculators"));
    container.querySelector("#sm-calc-lesson")?.addEventListener("click", () => navigate(`/learn/${def.topicId}`));
    container.querySelector("#sm-calc-ai")?.addEventListener("click", () => {
      if (typeof ctx.openChat === "function") {
        ctx.openChat({ type: "calculator", slug: def.slug, topic: def.topicId });
      }
    });
    container.querySelectorAll("[data-glossary]").forEach((btn) => {
      btn.addEventListener("click", () => navigate(`/learn/${def.topicId}?tab=dictionary&term=${btn.dataset.glossary}`));
    });

    container.querySelectorAll("[data-field]").forEach((input) => {
      input.addEventListener("input", (e) => {
        const key = e.target.dataset.field;
        const fieldDef = def.fields.find((x) => x.key === key);
        state[key] = fieldDef?.type === "number" ? Number(e.target.value) : e.target.value;
        const slider = container.querySelector(`[data-slider="${key}"]`);
        if (slider) slider.value = e.target.value;
      });
    });

    container.querySelectorAll("[data-slider]").forEach((slider) => {
      slider.addEventListener("input", (e) => {
        const key = e.target.dataset.slider;
        state[key] = Number(e.target.value);
        const inp = container.querySelector(`[data-field="${key}"]`);
        if (inp) inp.value = e.target.value;
      });
    });

    container.querySelector("#sm-calc-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      await runCalculation();
    });

    container.querySelector("#sm-calc-reset")?.addEventListener("click", async () => {
      def.fields.forEach((f) => {
        state[f.key] = f.default;
      });
      comparisonSnapshot = null;
      await runCalculation();
    });

    container.querySelector("#sm-calc-pin-compare")?.addEventListener("click", () => {
      if (latestResult) {
        comparisonSnapshot = { ...latestResult };
        notify("Baseline scenario pinned for comparison.", "success");
        renderWorkbench();
        drawCalcCharts(latestResult);
      }
    });

    container.querySelector("#sm-calc-export")?.addEventListener("click", () => {
      if (!latestResult) return;
      const rows = latestResult.yearly_breakdown?.length
        ? latestResult.yearly_breakdown
        : [Object.fromEntries(def.kpis.map((k) => [k.label, latestResult[k.key]]))];
      downloadCSV(`${def.slug}_smartmoney.csv`, rows);
      notify("Exported calculation table to CSV.", "success");
    });

    container.querySelector("#sm-calc-save")?.addEventListener("click", async () => {
      const consent = container.querySelector("#sm-calc-consent")?.checked;
      if (!consent) {
        notify(t(dict, "common.consent_required"), "warning");
        return;
      }
      if (!latestResult) return;
      const primaryKey = def.kpis[def.kpis.length - 1]?.key;
      try {
        await apiFetch(`${apiBase.learning}/calculators/saved`, {
          method: "POST",
          signal,
          body: JSON.stringify({
            calculator_type: def.slug,
            title: `${def.title}`,
            primary_amount: Number(latestResult[primaryKey] || 0),
            inputs_json: state,
            outputs_json: Object.fromEntries(def.kpis.map((k) => [k.key, latestResult[k.key]])),
            consent_granted: true,
          }),
        });
        notify("Calculation saved to your account.", "success");
      } catch (err) {
        notify(err.message || "Authentication required to save calculations.", "error");
      }
    });

    if (latestResult) {
      drawCalcCharts(latestResult);
    }
  };

  const runCalculation = async () => {
    const errs = validateFields();
    if (Object.keys(errs).length) {
      latestError = Object.values(errs)[0];
      renderWorkbench();
      return;
    }
    isLoading = true;
    latestError = null;
    renderWorkbench();

    try {
      const payload = { ...state };
      const res = await apiFetch(`${apiBase.learning}${def.endpoint}`, {
        method: "POST",
        signal,
        body: JSON.stringify(payload),
      });
      latestResult = res.data;
    } catch (err) {
      latestError = err.message || "Calculation failed.";
      latestResult = null;
    } finally {
      isLoading = false;
      renderWorkbench();
    }
  };

  await runCalculation();
}

function drawCalcCharts(res) {
  const cd = res.chart_data;
  if (!cd) return;

  if (cd.composition) {
    renderChart("sm-calc-chart-1", {
      type: "doughnut",
      data: {
        labels: cd.composition.labels,
        datasets: [
          {
            data: cd.composition.values.map((v) => Math.max(0, Number(v || 0))),
            backgroundColor: [SM_PALETTE.darkGreen, SM_PALETTE.primaryGreen, SM_PALETTE.accentLime, SM_PALETTE.info, SM_PALETTE.warning],
          },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
    });
  } else if (cd.labels && cd.values) {
    renderChart("sm-calc-chart-1", {
      type: "bar",
      data: {
        labels: cd.labels,
        datasets: [{ label: "Amount (₹)", data: cd.values, backgroundColor: SM_PALETTE.primaryGreen, borderRadius: 8 }],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } },
    });
  }

  if (cd.yearly) {
    const datasets = Object.entries(cd.yearly)
      .filter(([k]) => k !== "labels")
      .map(([k, arr], idx) => ({
        label: k.replace(/_/g, " "),
        data: arr,
        borderColor: idx === 0 ? SM_PALETTE.darkGreen : idx === 1 ? SM_PALETTE.primaryGreen : SM_PALETTE.info,
        backgroundColor: idx === 0 ? "rgba(16,61,54,0.12)" : "rgba(19,118,94,0.12)",
        tension: 0.25,
        fill: false,
      }));
    renderChart("sm-calc-chart-2", {
      type: "line",
      data: { labels: cd.yearly.labels, datasets },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
    });
  } else if (cd.future_cost && cd.purchasing_power) {
    renderChart("sm-calc-chart-2", {
      type: "line",
      data: {
        labels: cd.labels,
        datasets: [
          { label: "Future Cost", data: cd.future_cost, borderColor: SM_PALETTE.negative, tension: 0.25 },
          { label: "Purchasing Power", data: cd.purchasing_power, borderColor: SM_PALETTE.primaryGreen, tension: 0.25 },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } },
    });
  }
}

function renderBreakdownTable(res) {
  const rows = res.yearly_breakdown?.length ? res.yearly_breakdown : res.slab_breakdown?.length ? res.slab_breakdown : null;
  if (!rows) return "";
  const cols = Object.keys(rows[0]);
  return `
    <div class="sm-learn-card">
      <h4 style="margin-bottom:8px;">Tabular Schedule</h4>
      <div class="sm-learn-table-wrap">
        <table class="sm-learn-table">
          <thead><tr>${cols.map((c) => `<th>${escapeHtml(c.replace(/_/g, " "))}</th>`).join("")}</tr></thead>
          <tbody>
            ${rows
              .slice(0, 30)
              .map(
                (r) => `<tr>${cols
                  .map((c) => {
                    const v = r[c];
                    const formatted =
                      typeof v === "number" && !c.includes("year") && !c.includes("month") && !c.includes("percent")
                        ? formatINR(v)
                        : v;
                    return `<td>${escapeHtml(formatted)}</td>`;
                  })
                  .join("")}</tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>
    </div>
  `;
}
