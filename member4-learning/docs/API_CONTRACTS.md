# Member 4 API Contracts (`/api/v1/learning`)

All endpoints return the standard SmartMoney envelope:
```json
{
  "success": true,
  "data": {},
  "message": "Request successful",
  "meta": {"as_of": "2026-12-27T16:30:00+00:00", "source": "member4-learning", "demo": false}
}
```

## Health & Dashboard
- `GET /health` and `GET /api/v1/learning/health`
- `GET /api/v1/learning/dashboard?language=en` — Returns `knowledge_score`, `completed_lessons`, `streak`, `daily_fact`, `continue_learning`, `recommended_lesson`.

## Shared Calculator Contracts
- `GET /api/v1/learning/calculators` — Catalog of all 27 calculators.
- `POST /api/v1/learning/calculate/emi` — `{principal, annual_rate, months, rate_change}` → `previous_emi`, `new_emi`, `monthly_difference`, `annual_difference`, `previous_total_interest`, `new_total_interest`, `assumptions` (distinguishes `annualized_monthly_difference` vs `remaining_months_difference` when `months < 12`).
- `POST /api/v1/learning/calculate/expense-impact` — `{monthly_expense, percentage_change}` → `previous_expense`, `new_expense`, `monthly_difference`, `annual_difference`.
- `POST /api/v1/learning/calculate/inflation` — `{current_amount, annual_inflation, years}` → `current_amount`, `future_cost`, `difference`, `purchasing_power`, `yearly_breakdown`.
- `POST /api/v1/learning/calculate/budget` — `{monthly_income, monthly_expenses, monthly_investments}` → `remaining_balance`, `expense_ratio`, `investment_ratio`, `annual_remaining_balance` (handles `monthly_income = 0` without division by zero).
- `POST /api/v1/learning/calculate/sip` — `{monthly_investment, annual_return, years, timing, step_up_percent}`.

## Remaining 22 Calculator Endpoints (`POST /api/v1/learning/calculate/...`)
- Investments: `/step-up-sip`, `/lumpsum`, `/swp`, `/compound-interest`, `/cagr`, `/roi`, `/dividend-income`
- Banking & Borrowing: `/home-loan`, `/car-loan`, `/education-loan`, `/prepayment`, `/fixed-deposit`, `/recurring-deposit`, `/credit-card-interest`
- Personal Finance: `/emergency-fund`, `/retirement`, `/financial-goals`, `/net-worth`, `/salary-allocation`
- Rule-Dependent: `/income-tax`, `/epf`, `/take-home-salary` (returns `422 RULE_UNAVAILABLE` if requested FY lacks verified statutory rules)
- Consent-Gated Saved Calculations (Auth required): `GET /calculators/saved`, `POST /calculators/saved`, `DELETE /calculators/saved/{id}`

## Simulator & Stress Test
- `POST /api/v1/learning/simulate` — 7 flows: `start_20_vs_30`, `inflation_comparison`, `income_growth_and_saving`, `job_loss_runway`, `loan_rate_comparison`, `portfolio_drawdown`, `fixed_vs_stepup_sip`
- `POST /api/v1/learning/stress-test` — Supports `job_loss`, `medical_expense`, `rent_increase`, `salary_reduction`, `inflation_spike`, `rate_hike`, `family_emergency` with `expenses_include_emi` guard
- `GET/POST/DELETE /api/v1/learning/simulator/saved` (Auth + consent required)

## Learning Zone & Dictionary
- `GET /courses`, `GET /courses/{id}`, `GET /lessons/{id}`
- `POST /lessons/{id}/complete` (Auth required)
- `GET/POST /bookmarks`, `DELETE /bookmarks/{lesson_id}` (Auth required)
- `GET /glossary`, `GET /glossary/{term}` (`404 GLOSSARY_TERM_NOT_FOUND` when missing — for Member 2 fast lookup)

## Quizzes, Score & Admin
- `GET /quiz/daily`, `GET /quiz/topic/{topic}` (answers & explanations omitted before submission)
- `POST /quiz/news/{article_id}` (calls Member 2 `GET /news/{id}/facts` and optional `POST /quiz/wording`)
- `POST /quiz/submit` (Auth required, server-side grading, idempotent via `idempotency_key`, IST rollover)
- `GET /quiz/history` (Auth required), `GET /quiz/leaderboard`, `POST /quiz/leaderboard/preference` (Auth required)
- `GET /score`, `GET /progress`, `GET /recommendations` (Auth required)
- Staff-only `/admin/*`: `GET /admin/analytics`, `GET /admin/review-queue`, `POST /admin/review`, `POST /admin/courses`, `PUT /admin/translations`
