# Calculation Formulas, Timing Conventions & Statutory Rules

All financial calculations execute deterministically in Python (`backend/services/calculation_engine.py`) using `decimal.Decimal` precision (28 digits internally, `ROUND_HALF_UP` to 2 decimal places for display).

## Core Formulas
- **EMI:** `EMI = P * r * (1 + r)^n / ((1 + r)^n - 1)` where `r = annual_rate / (12 * 100)`. At `0%`, `EMI = P / n`.
- **SIP:** Monthly nominal rate `r = annual_return / (12 * 100)`. End-of-month: `Balance_t = Balance_{t-1} * (1 + r) + P_t`. Beginning-of-month: `Balance_t = (Balance_{t-1} + P_t) * (1 + r)`. At `0%`, accumulates `sum(P_t)`.
- **Inflation:** `Future Cost = Current * (1 + i)^n`; `Purchasing Power = Current / (1 + i)^n`.
- **Expense Impact:** `New = Previous * (1 + pct / 100)`; `Annual Difference = Monthly Difference * 12`.
- **Budget:** `Remaining = Income - Expenses - Investments`; when `Income == 0`, ratios return `0.00%`.
- **Recurring Deposit (Indian Bank Convention):** `M = sum_{k=1..n} P * (1 + r / 4)^((n - k + 1) / 3)`.

## Rule-Dependent Tools
- **Income Tax (`FY 2025-26` & `FY 2024-25`):**
  - FY 2025-26 New Regime (Finance Act 2025, effective 2025-04-01): ₹75,000 salaried standard deduction, 0-4L 0%, 4-8L 5%, 8-12L 10%, 12-16L 15%, 16-20L 20%, 20-24L 25%, >24L 30%, Section 87A rebate up to ₹12,00,000 taxable income + marginal relief + surcharge + 4% Health & Education Cess.
  - FY 2024-25 New Regime (Finance (No. 2) Act 2024) & Old Regime (50k std deduction, 80C/80D/NPS/HRA, age brackets).
  - Any unsupported Financial Year returns `422 RULE_UNAVAILABLE` rather than fabricating tax slabs.
- **EPF:** Uses EPFO notified `8.25%` p.a. (`FY 2024-25`, baseline `FY 2025-26`) with 8.33% EPS diversion capped at ₹15,000 wage ceiling (₹1,250/month).

## Daily Streak & Knowledge Score Rollover
- Daily streaks and quiz attempt dates roll over at **00:00 IST (`UTC+05:30`)**, while all database timestamps are stored in **UTC**.
- **Knowledge Score Formula:**
  `Topic Score = 0.80 * First-Attempt Accuracy + 0.10 * Practice Accuracy + 0.10 * Topic Lesson Completion (%)` (practice-only topics capped at `0.60 * Practice Accuracy + 0.10 * Lesson Completion`).
  `Overall Score = 0.75 * Mean(Assessed Topic Scores) + 0.25 * Overall Lesson Completion (%)`.
