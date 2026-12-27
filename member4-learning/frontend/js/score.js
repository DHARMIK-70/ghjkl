/** Financial Knowledge Score & Recommendations (/knowledge-score). */

import { renderChart, SM_PALETTE } from "./charts.js";
import { escapeHtml, formatPercent, t } from "./formatters.js";

export async function renderScoreView(container, ctx) {
  const { apiBase, apiFetch, language, navigate, dict, signal } = ctx;
  container.innerHTML = `<div class="sm-learn-skeleton"></div>`;

  let scoreData = null;
  let recsData = null;
  try {
    const [sRes, rRes] = await Promise.all([
      apiFetch(`${apiBase.learning}/score?language=${language}`, { signal }),
      apiFetch(`${apiBase.learning}/recommendations?language=${language}`, { signal }),
    ]);
    scoreData = sRes.data;
    recsData = rRes.data;
  } catch (err) {
    container.innerHTML = `<div class="sm-learn-banner sm-learn-banner-error">${escapeHtml(err.message || "Sign in to view your personalized knowledge score.")}</div>`;
    return;
  }

  const assessedTopics = (scoreData.topics || []).filter((tp) => tp.is_assessed);
  const pctDone = scoreData.total_lessons
    ? Math.round((scoreData.completed_lessons / scoreData.total_lessons) * 100)
    : 0;

  container.innerHTML = `
    <div class="sm-learn-header">
      <div>
        <h1 class="sm-learn-title">${escapeHtml(t(dict, "score.title"))}</h1>
        <p class="sm-learn-subtitle">${escapeHtml(t(dict, "score.subtitle"))}</p>
      </div>
      <span class="sm-learn-badge sm-learn-badge-warn">${escapeHtml(scoreData.disclaimer)}</span>
    </div>

    <div class="sm-learn-kpi-grid">
      <div class="sm-learn-kpi">
        <div class="sm-learn-kpi-label">${escapeHtml(t(dict, "score.overall"))}</div>
        <div class="sm-learn-kpi-value is-positive">${scoreData.overall_score} / 100</div>
      </div>
      <div class="sm-learn-kpi">
        <div class="sm-learn-kpi-label">First-Attempt Accuracy</div>
        <div class="sm-learn-kpi-value">${formatPercent(scoreData.first_attempt_accuracy)}</div>
      </div>
      <div class="sm-learn-kpi">
        <div class="sm-learn-kpi-label">Practice Accuracy</div>
        <div class="sm-learn-kpi-value">${formatPercent(scoreData.practice_accuracy)}</div>
      </div>
      <div class="sm-learn-kpi">
        <div class="sm-learn-kpi-label">Completed Lessons</div>
        <div class="sm-learn-kpi-value">${scoreData.completed_lessons} / ${scoreData.total_lessons} (${pctDone}%)</div>
      </div>
      <div class="sm-learn-kpi">
        <div class="sm-learn-kpi-label">${escapeHtml(t(dict, "score.streak"))}</div>
        <div class="sm-learn-kpi-value">${scoreData.current_streak} days (Best: ${scoreData.longest_streak})</div>
      </div>
      <div class="sm-learn-kpi">
        <div class="sm-learn-kpi-label">Total XP</div>
        <div class="sm-learn-kpi-value">${scoreData.total_xp} XP</div>
      </div>
    </div>

    <div class="sm-learn-grid sm-learn-grid-2" style="margin-bottom:16px;">
      <div class="sm-learn-card">
        <h3 style="font-size:17px;margin-bottom:8px;">Domain Mastery Radar</h3>
        ${
          scoreData.radar_ready
            ? `<div class="sm-learn-chart-box"><canvas id="sm-score-radar"></canvas></div>`
            : `<div class="sm-learn-banner">Assessed ${scoreData.assessed_count} of 3 minimum domains needed for a radar chart. Take topic quizzes to unlock the full radar!</div>`
        }
      </div>
      <div class="sm-learn-card">
        <h3 style="font-size:17px;margin-bottom:8px;">Historical Progress</h3>
        <div class="sm-learn-chart-box"><canvas id="sm-score-history"></canvas></div>
      </div>
    </div>

    <div class="sm-learn-card" style="margin-bottom:16px;">
      <h3 style="font-size:17px;margin-bottom:12px;">Topic Breakdown (Assessed & Unassessed)</h3>
      <div class="sm-learn-grid sm-learn-grid-2">
        ${(scoreData.topics || [])
          .map(
            (tp) => `
          <div class="sm-learn-kpi">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
              <strong>${escapeHtml(tp.label)}</strong>
              ${
                tp.is_assessed
                  ? `<span class="sm-learn-badge sm-learn-badge-lime sm-learn-num">${tp.score}/100</span>`
                  : `<span class="sm-learn-badge">${escapeHtml(t(dict, "score.unassessed"))}</span>`
              }
            </div>
            <div class="sm-learn-progress-bar">
              <div class="sm-learn-progress-fill" style="width:${tp.is_assessed ? tp.score : 0}%"></div>
            </div>
            <div style="margin-top:6px;font-size:12px;color:var(--sm-muted);display:flex;justify-content:space-between;">
              <span>${tp.is_assessed ? `First-try: ${tp.first_attempt_accuracy}% · Practice: ${tp.practice_accuracy}%` : "No quiz attempt yet"}</span>
              <button class="sm-learn-btn sm-learn-btn-ghost sm-learn-btn-sm" data-score-quiz="${escapeHtml(tp.topic_id)}">Quiz →</button>
            </div>
          </div>`
          )
          .join("")}
      </div>
    </div>

    <div class="sm-learn-grid sm-learn-grid-2" style="margin-bottom:16px;">
      <div class="sm-learn-card">
        <h3 style="font-size:17px;margin-bottom:10px;">${escapeHtml(t(dict, "score.recommendations"))}</h3>
        ${
          recsData?.recommendations?.length
            ? recsData.recommendations
                .map(
                  (r) => `
              <div class="sm-learn-banner" style="margin-bottom:10px;">
                <div><strong>${escapeHtml(r.title)}</strong></div>
                <div style="font-size:12px;margin:4px 0 8px;">${escapeHtml(r.reason)}</div>
                <div style="display:flex;gap:8px;flex-wrap:wrap;">
                  <button class="sm-learn-btn sm-learn-btn-secondary sm-learn-btn-sm" data-rec-nav="${escapeHtml(r.route)}">Open Lesson</button>
                  ${r.calculator_route ? `<button class="sm-learn-btn sm-learn-btn-primary sm-learn-btn-sm" data-rec-nav="${escapeHtml(r.calculator_route)}">Open Calculator</button>` : ""}
                </div>
              </div>`
                )
                .join("")
            : `<p style="font-size:13px;color:var(--sm-muted);">Complete a baseline quiz to unlock tailored remediation suggestions.</p>`
        }
      </div>
      <div class="sm-learn-card">
        <h3 style="font-size:17px;margin-bottom:10px;">Earned Achievements (${(scoreData.achievements || []).length})</h3>
        ${
          scoreData.achievements?.length
            ? scoreData.achievements
                .map(
                  (a) => `<div class="sm-learn-banner" style="margin-bottom:8px;"><strong>${escapeHtml(a.title)}</strong> (+${a.xp_reward} XP) — ${escapeHtml(a.description)}</div>`
                )
                .join("")
            : `<p style="font-size:13px;color:var(--sm-muted);">Complete lessons and quizzes to unlock badges.</p>`
        }
        <h4 style="margin:14px 0 6px;">${escapeHtml(t(dict, "score.formula_title"))}</h4>
        <p style="font-size:12px;color:var(--sm-muted);line-height:1.5;">${escapeHtml(scoreData.formula)}</p>
      </div>
    </div>
  `;

  if (scoreData.radar_ready) {
    renderChart("sm-score-radar", {
      type: "radar",
      data: {
        labels: assessedTopics.map((x) => x.label),
        datasets: [
          {
            label: "Topic Score",
            data: assessedTopics.map((x) => x.score),
            borderColor: SM_PALETTE.primaryGreen,
            backgroundColor: "rgba(19, 118, 94, 0.20)",
          },
        ],
      },
      options: { responsive: true, maintainAspectRatio: false, scales: { r: { min: 0, max: 100 } } },
    });
  }

  const pts = scoreData.history_points || [];
  renderChart("sm-score-history", {
    type: "line",
    data: {
      labels: pts.map((p) => p.date_ist),
      datasets: [
        {
          label: "Knowledge Score",
          data: pts.map((p) => p.overall_score),
          borderColor: SM_PALETTE.darkGreen,
          backgroundColor: "rgba(16, 61, 54, 0.12)",
          fill: true,
          tension: 0.25,
        },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false, scales: { y: { min: 0, max: 100 } } },
  });

  container.querySelectorAll("[data-score-quiz]").forEach((btn) => {
    btn.addEventListener("click", () => navigate(`/quiz/${btn.dataset.scoreQuiz}`));
  });
  container.querySelectorAll("[data-rec-nav]").forEach((btn) => {
    btn.addEventListener("click", () => navigate(btn.dataset.recNav));
  });
}
