/** Declarative metadata, inputs, sliders, worked examples, and FAQs for all 27 calculators. */

export const CALCULATOR_DEFS = [
  // 1. EMI (Shared Contract)
  {
    slug: "emi",
    category: "banking_borrowing",
    popular: true,
    title: "Loan EMI & Rate Impact Calculator",
    description: "Calculate monthly EMI, total interest, and the exact rupee impact of an interest-rate change.",
    endpoint: "/calculate/emi",
    lessonSlug: "how-repo-rate-changes-your-emi",
    topicId: "interest_rates",
    glossary: ["repo_rate", "basis_point", "emi", "amortization"],
    workedExample: "A ₹5,00,000 loan over 60 months at 8.50% has ₹10,258.27 EMI. A +0.25% (25 bps) rate hike raises EMI to ₹10,318.62 (+₹60.35/month).",
    faqs: [
      { q: "What happens at 0% interest?", a: "Monthly EMI equals Principal divided by total months (e.g., ₹12,000 / 12 = ₹1,000)." },
      { q: "What if fewer than 12 months remain?", a: "We display both the remaining-tenure total difference and the 12-month annualized run-rate separately." }
    ],
    fields: [
      { key: "principal", label: "Loan Principal", unit: "₹", type: "number", default: 500000, min: 1000, max: 50000000, step: 1000, slider: true },
      { key: "annual_rate", label: "Current Annual Rate", unit: "%", type: "number", default: 8.5, min: 0, max: 40, step: 0.05, slider: true },
      { key: "months", label: "Remaining Tenure", unit: "months", type: "number", default: 60, min: 1, max: 480, step: 1, slider: true },
      { key: "rate_change", label: "Rate Change", unit: "% pts", type: "number", default: 0.25, min: -10, max: 10, step: 0.05, slider: true }
    ],
    kpis: [
      { key: "previous_emi", label: "Current Monthly EMI", format: "inr" },
      { key: "new_emi", label: "Revised Monthly EMI", format: "inr" },
      { key: "monthly_difference", label: "Monthly Difference", format: "inr_diff" },
      { key: "annual_difference", label: "Annual / Remaining Impact", format: "inr_diff" },
      { key: "previous_total_interest", label: "Previous Total Interest", format: "inr" },
      { key: "new_total_interest", label: "New Total Interest", format: "inr" }
    ]
  },
  // 2. SIP
  {
    slug: "sip",
    category: "investments",
    popular: true,
    title: "SIP Calculator",
    description: "Project Systematic Investment Plan wealth with beginning or end-of-month deposits and annual step-up.",
    endpoint: "/calculate/sip",
    lessonSlug: "sip-power-of-compounding",
    topicId: "mutual_funds",
    glossary: ["sip", "nav", "compounding", "rupee_cost_averaging"],
    workedExample: "An end-of-month SIP of ₹10,000 for 10 years at 12% p.a. invests ₹12,00,000 and grows to ₹23,00,387 (illustrative).",
    faqs: [
      { q: "Are mutual fund SIP returns guaranteed?", a: "No. Equity and hybrid fund returns fluctuate with markets and are illustrative only." },
      { q: "What happens at 0% return?", a: "Total maturity equals the exact sum of your monthly deposits (e.g., ₹1,000 x 12 = ₹12,000)." }
    ],
    fields: [
      { key: "monthly_investment", label: "Monthly SIP Amount", unit: "₹", type: "number", default: 10000, min: 100, max: 1000000, step: 500, slider: true },
      { key: "annual_return", label: "Expected Annual Return", unit: "%", type: "number", default: 12, min: -50, max: 50, step: 0.5, slider: true },
      { key: "years", label: "Investment Duration", unit: "years", type: "number", default: 10, min: 1, max: 50, step: 1, slider: true },
      { key: "timing", label: "Deposit Timing", unit: "", type: "select", default: "end", options: [{ value: "end", label: "End of Month" }, { value: "beginning", label: "Beginning of Month" }] },
      { key: "step_up_percent", label: "Annual Step-Up (Optional)", unit: "%", type: "number", default: 0, min: 0, max: 50, step: 1, slider: true }
    ],
    kpis: [
      { key: "total_invested", label: "Total Invested", format: "inr" },
      { key: "estimated_returns", label: "Estimated Growth", format: "inr" },
      { key: "maturity_value", label: "Projected Value", format: "inr" }
    ]
  },
  // 3. Step-Up SIP
  {
    slug: "step-up-sip",
    category: "investments",
    popular: true,
    title: "Annual Step-Up SIP Calculator",
    description: "See how increasing your monthly SIP every year alongside salary increments boosts final wealth.",
    endpoint: "/calculate/step-up-sip",
    lessonSlug: "sip-power-of-compounding",
    topicId: "mutual_funds",
    glossary: ["step_up_sip", "sip", "compounding"],
    workedExample: "Starting ₹10,000/month with a 10% yearly step-up for 15 years at 12% adds extra deposits and extra compounding growth.",
    faqs: [{ q: "How are extra deposits separated?", a: "We compare your Step-Up SIP directly against a flat SIP to show extra deposits vs extra investment growth." }],
    fields: [
      { key: "monthly_investment", label: "Starting Monthly SIP", unit: "₹", type: "number", default: 10000, min: 100, max: 1000000, step: 500, slider: true },
      { key: "step_up_percent", label: "Annual Step-Up", unit: "%", type: "number", default: 10, min: 0, max: 50, step: 1, slider: true },
      { key: "annual_return", label: "Expected Annual Return", unit: "%", type: "number", default: 12, min: -50, max: 50, step: 0.5, slider: true },
      { key: "years", label: "Duration", unit: "years", type: "number", default: 15, min: 1, max: 50, step: 1, slider: true },
      { key: "timing", label: "Deposit Timing", unit: "", type: "select", default: "end", options: [{ value: "end", label: "End of Month" }, { value: "beginning", label: "Beginning of Month" }] }
    ],
    kpis: [
      { key: "total_invested", label: "Total Invested", format: "inr" },
      { key: "maturity_value", label: "Step-Up Maturity Value", format: "inr" },
      { key: "flat_sip_maturity_value", label: "Flat SIP Value", format: "inr" },
      { key: "extra_deposits_from_step_up", label: "Extra Deposits", format: "inr" },
      { key: "extra_returns_from_step_up", label: "Extra Growth", format: "inr" }
    ]
  },
  // 4. Lumpsum
  {
    slug: "lumpsum",
    category: "investments",
    popular: false,
    title: "Lumpsum Investment Calculator",
    description: "Calculate one-time investment growth across annual, quarterly, or monthly compounding.",
    endpoint: "/calculate/lumpsum",
    lessonSlug: "mutual-funds-basics",
    topicId: "mutual_funds",
    glossary: ["compounding", "cagr"],
    workedExample: "Investing ₹1,00,000 for 10 years at 12% p.a. (annual compounding) grows to ₹3,10,584.82.",
    faqs: [{ q: "Can negative returns be tested?", a: "Yes, negative rates down to -99% are supported to illustrate downside scenarios." }],
    fields: [
      { key: "principal", label: "One-Time Investment", unit: "₹", type: "number", default: 100000, min: 500, max: 100000000, step: 1000, slider: true },
      { key: "annual_return", label: "Expected Annual Return", unit: "%", type: "number", default: 12, min: -50, max: 50, step: 0.5, slider: true },
      { key: "years", label: "Duration", unit: "years", type: "number", default: 10, min: 1, max: 50, step: 1, slider: true },
      { key: "compounding", label: "Compounding", unit: "", type: "select", default: "annual", options: [{ value: "annual", label: "Annual" }, { value: "quarterly", label: "Quarterly" }, { value: "monthly", label: "Monthly" }] }
    ],
    kpis: [
      { key: "principal", label: "Invested Principal", format: "inr" },
      { key: "estimated_returns", label: "Estimated Gain", format: "inr" },
      { key: "maturity_value", label: "Projected Value", format: "inr" }
    ]
  },
  // 5. SWP
  {
    slug: "swp",
    category: "investments",
    popular: false,
    title: "Systematic Withdrawal Plan (SWP)",
    description: "Estimate retirement monthly withdrawals, ending balance, and exact corpus depletion month if withdrawals are too high.",
    endpoint: "/calculate/swp",
    lessonSlug: "retirement-corpus-and-swp",
    topicId: "retirement",
    glossary: ["swp", "longevity_risk", "liquidity"],
    workedExample: "With ₹30,00,000 earning 8% p.a. and withdrawing ₹25,000/month over 15 years, track remaining corpus or depletion.",
    faqs: [{ q: "What happens if the corpus hits ₹0?", a: "Withdrawals stop automatically and the calculator reports the exact month of depletion." }],
    fields: [
      { key: "initial_corpus", label: "Initial Corpus", unit: "₹", type: "number", default: 3000000, min: 10000, max: 500000000, step: 10000, slider: true },
      { key: "monthly_withdrawal", label: "Monthly Withdrawal", unit: "₹", type: "number", default: 25000, min: 0, max: 5000000, step: 1000, slider: true },
      { key: "annual_return", label: "Assumed Annual Return", unit: "%", type: "number", default: 8, min: -50, max: 40, step: 0.5, slider: true },
      { key: "years", label: "Duration", unit: "years", type: "number", default: 15, min: 1, max: 50, step: 1, slider: true },
      { key: "timing", label: "Withdrawal Timing", unit: "", type: "select", default: "end", options: [{ value: "end", label: "End of Month" }, { value: "beginning", label: "Beginning of Month" }] }
    ],
    kpis: [
      { key: "total_withdrawn", label: "Total Withdrawn", format: "inr" },
      { key: "final_balance", label: "Final Corpus", format: "inr" },
      { key: "months_sustained", label: "Months Sustained", format: "number" }
    ]
  },
  // 6. Compound Interest
  {
    slug: "compound-interest",
    category: "investments",
    popular: true,
    title: "Compound Interest Calculator",
    description: "Explore how compounding frequency (annual, quarterly, monthly, daily) affects interest growth.",
    endpoint: "/calculate/compound-interest",
    lessonSlug: "power-of-compounding",
    topicId: "personal_finance",
    glossary: ["compounding", "rule_of_72"],
    workedExample: "₹1,00,000 at 8% p.a. compounded quarterly for 5 years grows to ₹1,48,594.74.",
    faqs: [{ q: "Why is quarterly compounding higher than annual?", a: "Interest is credited 4 times a year and earns interest on itself sooner." }],
    fields: [
      { key: "principal", label: "Principal", unit: "₹", type: "number", default: 100000, min: 100, max: 100000000, step: 1000, slider: true },
      { key: "annual_rate", label: "Annual Rate", unit: "%", type: "number", default: 8, min: 0, max: 50, step: 0.25, slider: true },
      { key: "years", label: "Years", unit: "years", type: "number", default: 5, min: 0.5, max: 50, step: 0.5, slider: true },
      { key: "compounding_per_year", label: "Compounding / Year", unit: "", type: "select", default: 4, options: [{ value: 1, label: "Annually (1)" }, { value: 2, label: "Half-Yearly (2)" }, { value: 4, label: "Quarterly (4)" }, { value: 12, label: "Monthly (12)" }] }
    ],
    kpis: [
      { key: "principal", label: "Principal", format: "inr" },
      { key: "total_interest", label: "Compound Interest", format: "inr" },
      { key: "total_amount", label: "Total Amount", format: "inr" },
      { key: "effective_annual_rate", label: "Effective Yield", format: "percent" }
    ]
  },
  // 7. CAGR
  {
    slug: "cagr",
    category: "investments",
    popular: false,
    title: "CAGR Calculator",
    description: "Measure the annualized Compound Annual Growth Rate between a starting and ending value.",
    endpoint: "/calculate/cagr",
    lessonSlug: "understanding-cagr-and-roi",
    topicId: "stock_market",
    glossary: ["cagr", "roi"],
    workedExample: "Growing ₹1,00,000 to ₹2,00,000 over 6 years yields a 12.25% CAGR.",
    faqs: [{ q: "Can CAGR be negative?", a: "Yes, when ending value is lower than beginning value, CAGR is negative." }],
    fields: [
      { key: "beginning_value", label: "Beginning Value", unit: "₹", type: "number", default: 100000, min: 1, max: 1000000000, step: 1000, slider: true },
      { key: "ending_value", label: "Ending Value", unit: "₹", type: "number", default: 200000, min: 0, max: 1000000000, step: 1000, slider: true },
      { key: "years", label: "Duration", unit: "years", type: "number", default: 6, min: 0.5, max: 60, step: 0.5, slider: true }
    ],
    kpis: [
      { key: "cagr_percent", label: "CAGR (Annualized)", format: "percent" },
      { key: "absolute_return_percent", label: "Absolute Return", format: "percent" },
      { key: "total_gain_or_loss", label: "Total Gain / Loss", format: "inr" }
    ]
  },
  // 8. ROI
  {
    slug: "roi",
    category: "investments",
    popular: false,
    title: "ROI Calculator",
    description: "Compute absolute Return on Investment and optional annualized ROI.",
    endpoint: "/calculate/roi",
    lessonSlug: "understanding-cagr-and-roi",
    topicId: "stock_market",
    glossary: ["roi", "cagr"],
    workedExample: "Investing ₹50,000 and receiving ₹68,000 back gives ₹18,000 net gain (+36% ROI).",
    faqs: [{ q: "How does ROI differ from CAGR?", a: "ROI measures total percentage gain without factoring time unless annualized." }],
    fields: [
      { key: "invested_amount", label: "Invested Amount", unit: "₹", type: "number", default: 50000, min: 1, max: 1000000000, step: 500, slider: true },
      { key: "returned_amount", label: "Returned Value", unit: "₹", type: "number", default: 68000, min: 0, max: 1000000000, step: 500, slider: true },
      { key: "years", label: "Holding Period (Years)", unit: "years", type: "number", default: 3, min: 0.25, max: 50, step: 0.25, slider: true }
    ],
    kpis: [
      { key: "net_gain", label: "Net Gain / Loss", format: "inr" },
      { key: "roi_percent", label: "Absolute ROI", format: "percent" },
      { key: "annualized_roi_percent", label: "Annualized ROI", format: "percent" }
    ]
  },
  // 9. Dividend Income
  {
    slug: "dividend-income",
    category: "investments",
    popular: false,
    title: "Dividend Income Calculator",
    description: "Project periodic dividend cash flows with optional annual dividend growth.",
    endpoint: "/calculate/dividend-income",
    lessonSlug: "dividends-and-shareholder-yield",
    topicId: "stock_market",
    glossary: ["dividends", "dividend_yield"],
    workedExample: "₹5,00,000 invested at 3.5% yield pays ₹17,500 in Year 1 (₹1,458.33/month equivalent).",
    faqs: [{ q: "Are dividends tax-free in India?", a: "No, dividends are taxable in the hands of shareholders at applicable slab rates." }],
    fields: [
      { key: "investment_amount", label: "Portfolio Value", unit: "₹", type: "number", default: 500000, min: 1000, max: 100000000, step: 5000, slider: true },
      { key: "dividend_yield_percent", label: "Dividend Yield", unit: "%", type: "number", default: 3.5, min: 0, max: 30, step: 0.25, slider: true },
      { key: "annual_dividend_growth", label: "Annual Dividend Growth", unit: "%", type: "number", default: 5, min: -20, max: 30, step: 0.5, slider: true },
      { key: "years", label: "Projection Years", unit: "years", type: "number", default: 5, min: 1, max: 30, step: 1, slider: true },
      { key: "payout_frequency", label: "Payout Frequency", unit: "", type: "select", default: "annual", options: [{ value: "annual", label: "Annual" }, { value: "quarterly", label: "Quarterly" }, { value: "monthly", label: "Monthly" }] }
    ],
    kpis: [
      { key: "year1_annual_dividend", label: "Year 1 Dividend", format: "inr" },
      { key: "year1_monthly_equivalent", label: "Monthly Equivalent", format: "inr" },
      { key: "total_projected_dividends", label: "Cumulative Dividends", format: "inr" }
    ]
  },
  // 10. Home Loan
  {
    slug: "home-loan",
    category: "banking_borrowing",
    popular: true,
    title: "Home Loan EMI Calculator",
    description: "Plan down payment, loan amount, EMI, processing fee, and full amortization schedule.",
    endpoint: "/calculate/home-loan",
    lessonSlug: "how-repo-rate-changes-your-emi",
    topicId: "banking",
    glossary: ["home_loan_ltv", "emi", "amortization"],
    workedExample: "A ₹50,00,000 home with ₹10,00,000 down payment borrows ₹40,00,000 over 20 years at 8.50% (EMI ₹34,712.93).",
    faqs: [{ q: "Does this include stamp duty?", a: "No, registration and stamp duty vary by state and sit outside the loan principal." }],
    fields: [
      { key: "property_value", label: "Property Value", unit: "₹", type: "number", default: 5000000, min: 100000, max: 500000000, step: 50000, slider: true },
      { key: "down_payment", label: "Down Payment", unit: "₹", type: "number", default: 1000000, min: 0, max: 400000000, step: 50000, slider: true },
      { key: "annual_rate", label: "Interest Rate", unit: "%", type: "number", default: 8.5, min: 0, max: 25, step: 0.1, slider: true },
      { key: "years", label: "Loan Tenure", unit: "years", type: "number", default: 20, min: 1, max: 35, step: 1, slider: true },
      { key: "processing_fee_percent", label: "Processing Fee", unit: "%", type: "number", default: 0.5, min: 0, max: 5, step: 0.1 }
    ],
    kpis: [
      { key: "loan_amount", label: "Loan Amount", format: "inr" },
      { key: "monthly_emi", label: "Monthly EMI", format: "inr" },
      { key: "total_interest", label: "Total Interest", format: "inr" },
      { key: "total_payment", label: "Total Outflow", format: "inr" }
    ]
  },
  // 11. Car Loan
  {
    slug: "car-loan",
    category: "banking_borrowing",
    popular: false,
    title: "Car Loan Calculator",
    description: "Calculate monthly auto EMI and total interest cost over 1–7 years.",
    endpoint: "/calculate/car-loan",
    lessonSlug: "how-repo-rate-changes-your-emi",
    topicId: "banking",
    glossary: ["emi", "amortization"],
    workedExample: "A ₹10,00,000 car with ₹2,00,000 down payment financed at 9.25% for 5 years has ₹16,703.89 monthly EMI.",
    faqs: [{ q: "Why prefer shorter car loan tenures?", a: "Cars depreciate quickly; shorter tenures cut total interest dramatically." }],
    fields: [
      { key: "vehicle_price", label: "On-Road Vehicle Price", unit: "₹", type: "number", default: 1000000, min: 50000, max: 50000000, step: 10000, slider: true },
      { key: "down_payment", label: "Down Payment", unit: "₹", type: "number", default: 200000, min: 0, max: 40000000, step: 10000, slider: true },
      { key: "annual_rate", label: "Interest Rate", unit: "%", type: "number", default: 9.25, min: 0, max: 30, step: 0.1, slider: true },
      { key: "years", label: "Tenure", unit: "years", type: "number", default: 5, min: 1, max: 10, step: 1, slider: true }
    ],
    kpis: [
      { key: "loan_amount", label: "Loan Amount", format: "inr" },
      { key: "monthly_emi", label: "Monthly EMI", format: "inr" },
      { key: "total_interest", label: "Total Interest", format: "inr" },
      { key: "total_outflow_with_down_payment", label: "Total Car Cost", format: "inr" }
    ]
  },
  // 12. Education Loan
  {
    slug: "education-loan",
    category: "banking_borrowing",
    popular: false,
    title: "Education Loan Calculator",
    description: "Model study-period moratorium interest accrual and post-graduation EMI.",
    endpoint: "/calculate/education-loan",
    lessonSlug: "how-repo-rate-changes-your-emi",
    topicId: "banking",
    glossary: ["education_loan", "moratorium", "simple_interest"],
    workedExample: "₹10,00,000 at 9.5% with 24-month simple-interest moratorium accrues ₹1,90,000 before EMIs begin.",
    faqs: [{ q: "Why does paying moratorium interest early help?", a: "It prevents unpaid study-period interest from capitalizing into the loan principal." }],
    fields: [
      { key: "principal", label: "Loan Sanctioned", unit: "₹", type: "number", default: 1000000, min: 10000, max: 50000000, step: 10000, slider: true },
      { key: "annual_rate", label: "Annual Interest Rate", unit: "%", type: "number", default: 9.5, min: 0, max: 25, step: 0.25, slider: true },
      { key: "repayment_years", label: "Repayment Tenure", unit: "years", type: "number", default: 7, min: 1, max: 20, step: 1, slider: true },
      { key: "moratorium_months", label: "Moratorium Period", unit: "months", type: "number", default: 24, min: 0, max: 60, step: 3, slider: true }
    ],
    kpis: [
      { key: "moratorium_interest", label: "Moratorium Interest", format: "inr" },
      { key: "capitalized_principal", label: "Repayment Principal", format: "inr" },
      { key: "monthly_emi", label: "Monthly EMI", format: "inr" },
      { key: "total_interest", label: "Total Interest", format: "inr" }
    ]
  },
  // 13. Prepayment
  {
    slug: "prepayment",
    category: "banking_borrowing",
    popular: false,
    title: "Loan Prepayment Savings Calculator",
    description: "Measure months and interest saved by adding extra monthly EMI or a one-time lump-sum prepayment.",
    endpoint: "/calculate/prepayment",
    lessonSlug: "how-repo-rate-changes-your-emi",
    topicId: "banking",
    glossary: ["prepayment", "amortization"],
    workedExample: "Adding ₹3,000/month extra plus ₹1,00,000 in month 12 on a ₹30L 20-year loan saves lakhs in interest and years of tenure.",
    faqs: [{ q: "Are floating home loans penalized for prepayment?", a: "RBI prohibits prepayment/foreclosure penalties on floating-rate individual loans." }],
    fields: [
      { key: "principal", label: "Outstanding Principal", unit: "₹", type: "number", default: 3000000, min: 10000, max: 500000000, step: 10000, slider: true },
      { key: "annual_rate", label: "Annual Interest Rate", unit: "%", type: "number", default: 8.5, min: 0, max: 30, step: 0.1, slider: true },
      { key: "months", label: "Remaining Months", unit: "months", type: "number", default: 240, min: 6, max: 420, step: 6, slider: true },
      { key: "extra_monthly_emi", label: "Extra Monthly Payment", unit: "₹", type: "number", default: 3000, min: 0, max: 1000000, step: 500, slider: true },
      { key: "lump_sum_prepayment", label: "One-Time Lump Sum", unit: "₹", type: "number", default: 100000, min: 0, max: 50000000, step: 5000, slider: true },
      { key: "prepayment_at_month", label: "Lump Sum At Month", unit: "month", type: "number", default: 12, min: 1, max: 360, step: 1 }
    ],
    kpis: [
      { key: "original_emi", label: "Original EMI", format: "inr" },
      { key: "months_saved", label: "Months Saved", format: "number" },
      { key: "interest_saved", label: "Interest Saved", format: "inr" },
      { key: "new_total_interest", label: "Revised Interest", format: "inr" }
    ]
  },
  // 14. Fixed Deposit
  {
    slug: "fixed-deposit",
    category: "banking_borrowing",
    popular: true,
    title: "Fixed Deposit (FD) Calculator",
    description: "Calculate cumulative FD maturity or non-cumulative periodic interest payouts.",
    endpoint: "/calculate/fixed-deposit",
    lessonSlug: "fd-vs-rd-vs-debt-funds",
    topicId: "banking",
    glossary: ["fixed_deposit", "dicgc"],
    workedExample: "₹1,00,000 in a 5-year cumulative FD at 7.0% (quarterly compounded) matures at ₹1,41,477.82.",
    faqs: [{ q: "Is FD interest taxable?", a: "Yes, FD interest is taxable at your slab rate; TDS applies above statutory bank limits." }],
    fields: [
      { key: "principal", label: "Deposit Amount", unit: "₹", type: "number", default: 100000, min: 1000, max: 100000000, step: 1000, slider: true },
      { key: "annual_rate", label: "Annual FD Rate", unit: "%", type: "number", default: 7.0, min: 0, max: 20, step: 0.1, slider: true },
      { key: "years", label: "Tenure", unit: "years", type: "number", default: 5, min: 0.5, max: 25, step: 0.5, slider: true },
      { key: "compounding", label: "Compounding", unit: "", type: "select", default: "quarterly", options: [{ value: "quarterly", label: "Quarterly (Standard)" }, { value: "monthly", label: "Monthly" }, { value: "annual", label: "Annual" }] },
      { key: "payout_mode", label: "Payout Type", unit: "", type: "select", default: "cumulative", options: [{ value: "cumulative", label: "Cumulative (At Maturity)" }, { value: "non_cumulative", label: "Periodic Payout" }] }
    ],
    kpis: [
      { key: "principal", label: "Principal", format: "inr" },
      { key: "total_interest", label: "Total Interest", format: "inr" },
      { key: "maturity_amount", label: "Maturity Amount", format: "inr" }
    ]
  },
  // 15. Recurring Deposit
  {
    slug: "recurring-deposit",
    category: "banking_borrowing",
    popular: false,
    title: "Recurring Deposit (RD) Calculator",
    description: "Calculate monthly RD maturity value using standard Indian bank quarterly compounding.",
    endpoint: "/calculate/recurring-deposit",
    lessonSlug: "fd-vs-rd-vs-debt-funds",
    topicId: "banking",
    glossary: ["recurring_deposit", "dicgc"],
    workedExample: "₹5,000/month for 24 months at 7.0% p.a. deposits ₹1,20,000 and matures around ₹1,29,115.",
    faqs: [{ q: "Why quarterly compounding for RDs?", a: "Scheduled Indian banks compound RD interest every quarter." }],
    fields: [
      { key: "monthly_deposit", label: "Monthly Deposit", unit: "₹", type: "number", default: 5000, min: 100, max: 1000000, step: 500, slider: true },
      { key: "annual_rate", label: "Annual RD Rate", unit: "%", type: "number", default: 7.0, min: 0, max: 20, step: 0.1, slider: true },
      { key: "months", label: "Tenure", unit: "months", type: "number", default: 24, min: 3, max: 120, step: 3, slider: true }
    ],
    kpis: [
      { key: "total_deposited", label: "Total Deposited", format: "inr" },
      { key: "total_interest", label: "Interest Earned", format: "inr" },
      { key: "maturity_amount", label: "Maturity Value", format: "inr" }
    ]
  },
  // 16. Credit Card Interest
  {
    slug: "credit-card-interest",
    category: "banking_borrowing",
    popular: false,
    title: "Credit Card Interest & Payoff Calculator",
    description: "Understand revolving monthly interest (APR) and detect minimum-due debt traps.",
    endpoint: "/calculate/credit-card-interest",
    lessonSlug: "fd-vs-rd-vs-debt-funds",
    topicId: "banking",
    glossary: ["credit_card_apr", "debt_trap", "credit_score"],
    workedExample: "₹50,000 at 3.5%/month (~51.1% effective APR) paying ₹3,500/month takes 20 months and costs ~₹19,200 in interest.",
    faqs: [{ q: "What triggers a debt-trap warning?", a: "When your monthly payment is less than or equal to the first month's interest charge." }],
    fields: [
      { key: "outstanding_balance", label: "Unpaid Card Balance", unit: "₹", type: "number", default: 50000, min: 500, max: 5000000, step: 1000, slider: true },
      { key: "monthly_interest_rate", label: "Monthly Interest Rate", unit: "%/mo", type: "number", default: 3.5, min: 0, max: 10, step: 0.1, slider: true },
      { key: "monthly_payment", label: "Planned Monthly Payment", unit: "₹", type: "number", default: 4000, min: 100, max: 5000000, step: 500, slider: true }
    ],
    kpis: [
      { key: "effective_apr", label: "Effective Annual APR", format: "percent" },
      { key: "months_to_payoff", label: "Months to Pay Off", format: "number" },
      { key: "total_interest_paid", label: "Total Interest Paid", format: "inr" },
      { key: "total_paid", label: "Total Outflow", format: "inr" }
    ]
  },
  // 17. Monthly Budget (Shared Contract)
  {
    slug: "monthly-budget",
    category: "personal_finance",
    popular: true,
    title: "Monthly Budget Calculator",
    description: "Check remaining monthly surplus, expense ratio, investment ratio, and annual savings capacity.",
    endpoint: "/calculate/budget",
    lessonSlug: "time-value-and-cashflow",
    topicId: "personal_finance",
    glossary: ["zero_based_budget", "budget_50_30_20"],
    workedExample: "Income ₹54,000, expenses ₹25,000, investments ₹5,000 leaves ₹24,000/month (₹2,88,000/year).",
    faqs: [{ q: "What if monthly income is ₹0?", a: "Expense and investment ratios safely report 0.00% instead of failing." }],
    fields: [
      { key: "monthly_income", label: "Monthly Net Income", unit: "₹", type: "number", default: 54000, min: 0, max: 10000000, step: 1000, slider: true },
      { key: "monthly_expenses", label: "Monthly Expenses", unit: "₹", type: "number", default: 25000, min: 0, max: 10000000, step: 500, slider: true },
      { key: "monthly_investments", label: "Monthly Investments", unit: "₹", type: "number", default: 5000, min: 0, max: 10000000, step: 500, slider: true }
    ],
    kpis: [
      { key: "remaining_balance", label: "Remaining Monthly Balance", format: "inr" },
      { key: "expense_ratio", label: "Expense Ratio", format: "percent" },
      { key: "investment_ratio", label: "Investment Ratio", format: "percent" },
      { key: "annual_remaining_balance", label: "Annual Remaining Balance", format: "inr" }
    ]
  },
  // 18. Emergency Fund
  {
    slug: "emergency-fund",
    category: "personal_finance",
    popular: true,
    title: "Emergency Fund Calculator",
    description: "Size a 3–12 month liquid safety buffer covering essential expenses and mandatory EMIs.",
    endpoint: "/calculate/emergency-fund",
    lessonSlug: "building-your-emergency-fund",
    topicId: "personal_finance",
    glossary: ["emergency_fund", "financial_runway", "liquidity"],
    workedExample: "₹30,000 essentials + ₹10,000 EMI for 6 months requires ₹2,40,000 emergency savings.",
    faqs: [{ q: "Where should emergency cash stay?", a: "In liquid accounts such as high-yield savings, sweep-in FDs, or liquid funds." }],
    fields: [
      { key: "monthly_essential_expenses", label: "Monthly Essential Expenses", unit: "₹", type: "number", default: 30000, min: 0, max: 5000000, step: 1000, slider: true },
      { key: "monthly_emi", label: "Monthly Mandatory EMIs", unit: "₹", type: "number", default: 10000, min: 0, max: 5000000, step: 500, slider: true },
      { key: "months_coverage", label: "Target Months Coverage", unit: "months", type: "number", default: 6, min: 1, max: 24, step: 1, slider: true },
      { key: "current_emergency_savings", label: "Current Emergency Savings", unit: "₹", type: "number", default: 90000, min: 0, max: 50000000, step: 5000, slider: true },
      { key: "monthly_contribution", label: "Monthly Addition", unit: "₹", type: "number", default: 10000, min: 0, max: 1000000, step: 500, slider: true }
    ],
    kpis: [
      { key: "target_emergency_fund", label: "Target Emergency Fund", format: "inr" },
      { key: "shortfall", label: "Current Shortfall", format: "inr" },
      { key: "current_runway_months", label: "Current Runway (Months)", format: "number" },
      { key: "months_to_target", label: "Months to Target", format: "number" }
    ]
  },
  // 19. Inflation (Shared Contract)
  {
    slug: "inflation",
    category: "personal_finance",
    popular: true,
    title: "Inflation & Purchasing Power Calculator",
    description: "See how inflation increases future costs and erodes the real purchasing power of idle cash.",
    endpoint: "/calculate/inflation",
    lessonSlug: "inflation-and-purchasing-power",
    topicId: "inflation",
    glossary: ["inflation", "cpi", "purchasing_power"],
    workedExample: "₹1,00,000 today costs ₹1,79,084.77 in 10 years at 6% inflation, while ₹1,00,000 cash shrinks to ₹55,839.48 purchasing power.",
    faqs: [{ q: "What happens at 0% inflation?", a: "Future cost and purchasing power remain equal to the current amount." }],
    fields: [
      { key: "current_amount", label: "Current Expense / Amount", unit: "₹", type: "number", default: 100000, min: 0, max: 100000000, step: 1000, slider: true },
      { key: "annual_inflation", label: "Annual Inflation Rate", unit: "%", type: "number", default: 6, min: -10, max: 30, step: 0.25, slider: true },
      { key: "years", label: "Time Horizon", unit: "years", type: "number", default: 10, min: 1, max: 60, step: 1, slider: true }
    ],
    kpis: [
      { key: "current_amount", label: "Current Amount", format: "inr" },
      { key: "future_cost", label: "Future Equivalent Cost", format: "inr" },
      { key: "difference", label: "Inflation Cost Rise", format: "inr" },
      { key: "purchasing_power", label: "Purchasing Power Today", format: "inr" }
    ]
  },
  // 20. Retirement
  {
    slug: "retirement",
    category: "personal_finance",
    popular: true,
    title: "Retirement Planning Calculator",
    description: "Estimate inflation-adjusted retirement corpus and monthly SIP required from today.",
    endpoint: "/calculate/retirement",
    lessonSlug: "retirement-corpus-and-swp",
    topicId: "retirement",
    glossary: ["retirement_corpus", "swp", "inflation"],
    workedExample: "Starting at age 28, retiring at 60 with ₹40,000 current monthly expenses models inflation-adjusted retirement income.",
    faqs: [{ q: "Does it adjust retirement expenses for inflation?", a: "Yes, both pre-retirement inflation and post-retirement real return are modeled." }],
    fields: [
      { key: "current_age", label: "Current Age", unit: "yrs", type: "number", default: 28, min: 18, max: 70, step: 1, slider: true },
      { key: "retirement_age", label: "Retirement Age", unit: "yrs", type: "number", default: 60, min: 30, max: 80, step: 1, slider: true },
      { key: "life_expectancy", label: "Life Expectancy", unit: "yrs", type: "number", default: 85, min: 60, max: 100, step: 1 },
      { key: "current_monthly_expenses", label: "Current Monthly Expenses", unit: "₹", type: "number", default: 40000, min: 1000, max: 5000000, step: 1000, slider: true },
      { key: "inflation_rate", label: "Expected Inflation", unit: "%", type: "number", default: 6, min: 0, max: 15, step: 0.25 },
      { key: "pre_retirement_return", label: "Pre-Retirement Return", unit: "%", type: "number", default: 12, min: 0, max: 30, step: 0.5 },
      { key: "post_retirement_return", label: "Post-Retirement Return", unit: "%", type: "number", default: 7, min: 0, max: 20, step: 0.5 },
      { key: "current_savings", label: "Existing Retirement Savings", unit: "₹", type: "number", default: 200000, min: 0, max: 100000000, step: 10000 }
    ],
    kpis: [
      { key: "monthly_expense_at_retirement", label: "Monthly Expense @ Retire", format: "inr" },
      { key: "required_retirement_corpus", label: "Required Corpus", format: "inr" },
      { key: "required_monthly_sip", label: "Monthly SIP Needed", format: "inr" }
    ]
  },
  // 21. Financial Goals
  {
    slug: "financial-goals",
    category: "personal_finance",
    popular: false,
    title: "Financial Goal Planner",
    description: "Adjust any milestone goal for inflation and compute the monthly SIP required.",
    endpoint: "/calculate/financial-goals",
    lessonSlug: "building-your-emergency-fund",
    topicId: "personal_finance",
    glossary: ["financial_goal", "inflation", "sip"],
    workedExample: "A ₹10,00,000 education goal in 8 years at 7% inflation becomes ₹17,18,186, requiring a monthly SIP.",
    faqs: [{ q: "Why adjust goals for inflation?", a: "Tuition, weddings, and travel grow pricier over multi-year horizons." }],
    fields: [
      { key: "goal_name", label: "Goal Name", unit: "", type: "text", default: "Higher Education" },
      { key: "current_goal_cost", label: "Cost in Today's Rupees", unit: "₹", type: "number", default: 1000000, min: 1000, max: 500000000, step: 10000, slider: true },
      { key: "years", label: "Years Until Goal", unit: "years", type: "number", default: 8, min: 1, max: 40, step: 1, slider: true },
      { key: "inflation_rate", label: "Goal Inflation", unit: "%", type: "number", default: 7, min: 0, max: 20, step: 0.25 },
      { key: "expected_return", label: "Expected Return", unit: "%", type: "number", default: 11, min: -20, max: 30, step: 0.5 },
      { key: "existing_savings", label: "Already Saved", unit: "₹", type: "number", default: 100000, min: 0, max: 500000000, step: 5000 }
    ],
    kpis: [
      { key: "inflation_adjusted_target", label: "Inflation-Adjusted Target", format: "inr" },
      { key: "shortfall_to_fund", label: "Funding Gap", format: "inr" },
      { key: "required_monthly_sip", label: "Monthly SIP Required", format: "inr" }
    ]
  },
  // 22. Net Worth
  {
    slug: "net-worth",
    category: "personal_finance",
    popular: false,
    title: "Personal Net Worth Calculator",
    description: "Sum liquid, investment, and property assets minus loans and short-term debts.",
    endpoint: "/calculate/net-worth",
    lessonSlug: "time-value-and-cashflow",
    topicId: "personal_finance",
    glossary: ["net_worth", "liquidity"],
    workedExample: "Assets of ₹25,00,000 minus liabilities of ₹8,00,000 give ₹17,00,000 Net Worth.",
    faqs: [{ q: "How often should I track net worth?", a: "Quarterly or semi-annually keeps focus on long-term progress." }],
    fields: [
      { key: "liquid_assets", label: "Bank & Liquid Savings", unit: "₹", type: "number", default: 300000, min: 0, max: 1000000000, step: 5000 },
      { key: "investments", label: "MF, Stocks, EPF & Gold", unit: "₹", type: "number", default: 1200000, min: 0, max: 1000000000, step: 10000 },
      { key: "property_and_other_assets", label: "Property & Other Assets", unit: "₹", type: "number", default: 1000000, min: 0, max: 1000000000, step: 25000 },
      { key: "home_and_other_loans", label: "Home / Auto / Edu Loans", unit: "₹", type: "number", default: 750000, min: 0, max: 1000000000, step: 10000 },
      { key: "credit_card_and_short_debt", label: "Credit Card & Short Debt", unit: "₹", type: "number", default: 50000, min: 0, max: 100000000, step: 1000 }
    ],
    kpis: [
      { key: "total_assets", label: "Total Assets", format: "inr" },
      { key: "total_liabilities", label: "Total Liabilities", format: "inr" },
      { key: "net_worth", label: "Net Worth", format: "inr" },
      { key: "debt_to_asset_ratio_percent", label: "Debt-to-Asset Ratio", format: "percent" }
    ]
  },
  // 23. Monthly Expense Impact (Shared Contract)
  {
    slug: "expense-impact",
    category: "personal_finance",
    popular: false,
    title: "Monthly Expense Impact Calculator",
    description: "Translate a percentage rise in groceries, fuel, or rent into exact monthly and annual rupee impact.",
    endpoint: "/calculate/expense-impact",
    lessonSlug: "inflation-and-purchasing-power",
    topicId: "inflation",
    glossary: ["inflation", "cpi"],
    workedExample: "A ₹4,000 monthly expense rising by 10% becomes ₹4,400 (+₹400/month and +₹4,800/year).",
    faqs: [{ q: "Can percentage decreases be tested?", a: "Yes, negative percentage changes down to -100% show savings." }],
    fields: [
      { key: "monthly_expense", label: "Current Monthly Expense", unit: "₹", type: "number", default: 4000, min: 0, max: 10000000, step: 100, slider: true },
      { key: "percentage_change", label: "Percentage Change", unit: "%", type: "number", default: 10, min: -100, max: 200, step: 0.5, slider: true }
    ],
    kpis: [
      { key: "previous_expense", label: "Previous Monthly", format: "inr" },
      { key: "new_expense", label: "New Monthly", format: "inr" },
      { key: "monthly_difference", label: "Monthly Difference", format: "inr_diff" },
      { key: "annual_difference", label: "Annual Difference", format: "inr_diff" }
    ]
  },
  // 24. Salary Allocation
  {
    slug: "salary-allocation",
    category: "personal_finance",
    popular: false,
    title: "Salary Allocation (50/30/20) Calculator",
    description: "Split monthly net take-home pay into Needs, Wants, and Savings & Investments.",
    endpoint: "/calculate/salary-allocation",
    lessonSlug: "zero-based-and-50-30-20-budgeting",
    topicId: "personal_finance",
    glossary: ["budget_50_30_20", "lifestyle_inflation"],
    workedExample: "On ₹60,000 monthly net pay, 50/30/20 assigns ₹30,000 Needs, ₹18,000 Wants, ₹12,000 Savings.",
    faqs: [{ q: "Must percentages equal 100%?", a: "Yes, Needs + Wants + Savings must add up to 100%." }],
    fields: [
      { key: "monthly_net_income", label: "Monthly Net Salary", unit: "₹", type: "number", default: 60000, min: 0, max: 10000000, step: 1000, slider: true },
      { key: "needs_percent", label: "Needs Share", unit: "%", type: "number", default: 50, min: 0, max: 100, step: 1 },
      { key: "wants_percent", label: "Wants Share", unit: "%", type: "number", default: 30, min: 0, max: 100, step: 1 },
      { key: "savings_percent", label: "Savings & Investments Share", unit: "%", type: "number", default: 20, min: 0, max: 100, step: 1 }
    ],
    kpis: [
      { key: "needs_monthly", label: "Needs / Month", format: "inr" },
      { key: "wants_monthly", label: "Wants / Month", format: "inr" },
      { key: "savings_monthly", label: "Savings / Month", format: "inr" },
      { key: "annual_savings", label: "Annual Savings", format: "inr" }
    ]
  },
  // 25. Income Tax (Rule-Dependent)
  {
    slug: "income-tax",
    category: "rule_dependent",
    popular: true,
    title: "Indian Income Tax Calculator (FY 2024-25 & 2025-26)",
    description: "Official Finance Act 2025 / Finance (No. 2) Act 2024 New & Old Regime tax with Section 87A rebate and 4% cess.",
    endpoint: "/calculate/income-tax",
    lessonSlug: "old-vs-new-tax-regime-india",
    topicId: "taxation",
    glossary: ["new_tax_regime", "old_tax_regime", "standard_deduction", "section_87a"],
    workedExample: "Salaried income ₹12,50,000 in FY 2025-26 New Regime deducts ₹75,000 (taxable ₹11,75,000 <= ₹12,00,000) -> ₹0 tax via Section 87A.",
    faqs: [
      { q: "What if I pick an unsupported Financial Year?", a: "The tool stays disabled for unverified years and states exactly which statutory slabs are missing." }
    ],
    fields: [
      { key: "financial_year", label: "Financial Year", unit: "", type: "select", default: "2025-26", options: [{ value: "2025-26", label: "FY 2025-26 (AY 2026-27)" }, { value: "2024-25", label: "FY 2024-25 (AY 2025-26)" }, { value: "2026-27", label: "FY 2026-27 (Rules Unavailable)" }] },
      { key: "regime", label: "Tax Regime", unit: "", type: "select", default: "new", options: [{ value: "new", label: "New Regime (Sec 115BAC)" }, { value: "old", label: "Old Regime (With Deductions)" }] },
      { key: "annual_gross_income", label: "Annual Gross Income", unit: "₹", type: "number", default: 1400000, min: 0, max: 100000000, step: 25000, slider: true },
      { key: "age_category", label: "Age Group (Old Regime)", unit: "", type: "select", default: "below_60", options: [{ value: "below_60", label: "Below 60" }, { value: "senior_60_80", label: "Senior (60–80)" }, { value: "super_senior_80_plus", label: "Super Senior (80+)" }] },
      { key: "deduction_80c", label: "Sec 80C (Old Regime)", unit: "₹", type: "number", default: 150000, min: 0, max: 150000, step: 5000 },
      { key: "deduction_80d", label: "Sec 80D Health (Old Regime)", unit: "₹", type: "number", default: 25000, min: 0, max: 100000, step: 5000 },
      { key: "hra_exemption", label: "HRA Exemption (Old Regime)", unit: "₹", type: "number", default: 0, min: 0, max: 5000000, step: 5000 }
    ],
    kpis: [
      { key: "taxable_income", label: "Taxable Income", format: "inr" },
      { key: "rebate_87a", label: "Sec 87A Rebate", format: "inr" },
      { key: "health_and_education_cess", label: "4% Health & Edu Cess", format: "inr" },
      { key: "total_tax_payable", label: "Total Tax Payable", format: "inr" },
      { key: "post_tax_income", label: "Post-Tax Income", format: "inr" }
    ]
  },
  // 26. EPF (Rule-Dependent)
  {
    slug: "epf",
    category: "rule_dependent",
    popular: false,
    title: "EPF Corpus Calculator (EPFO 8.25%)",
    description: "Calculate Employees' Provident Fund accumulation with official EPFO rate and ₹15,000 EPS wage cap.",
    endpoint: "/calculate/epf",
    lessonSlug: "epf-ppf-and-nps-basics",
    topicId: "retirement",
    glossary: ["epf", "eps_pension", "uan"],
    workedExample: "₹30,000 monthly Basic+DA at 8.25% p.a. with 5% annual salary growth over 25 years builds a substantial EPF corpus.",
    faqs: [{ q: "Why is employer EPF lower than 12%?", a: "8.33% up to ₹15,000 basic (₹1,250/month) diverts to EPS pension when the wage cap applies." }],
    fields: [
      { key: "financial_year", label: "EPFO Rule Year", unit: "", type: "select", default: "2024-25", options: [{ value: "2024-25", label: "FY 2024-25 (8.25% Notified)" }, { value: "2025-26", label: "FY 2025-26 (8.25% Baseline)" }] },
      { key: "monthly_basic_da", label: "Monthly Basic + DA", unit: "₹", type: "number", default: 30000, min: 1000, max: 2000000, step: 1000, slider: true },
      { key: "employee_percent", label: "Employee Contribution", unit: "%", type: "number", default: 12, min: 12, max: 100, step: 1 },
      { key: "employer_percent", label: "Employer Contribution", unit: "%", type: "number", default: 12, min: 0, max: 25, step: 1 },
      { key: "annual_salary_growth", label: "Annual Salary Growth", unit: "%", type: "number", default: 5, min: 0, max: 30, step: 0.5 },
      { key: "years", label: "Contribution Years", unit: "years", type: "number", default: 25, min: 1, max: 40, step: 1, slider: true },
      { key: "current_epf_balance", label: "Current EPF Balance", unit: "₹", type: "number", default: 0, min: 0, max: 50000000, step: 10000 }
    ],
    kpis: [
      { key: "epf_interest_rate_percent", label: "EPFO Interest Rate", format: "percent" },
      { key: "total_employee_contribution", label: "Employee Share", format: "inr" },
      { key: "total_employer_epf_contribution", label: "Employer EPF Share", format: "inr" },
      { key: "total_interest_earned", label: "Interest Earned", format: "inr" },
      { key: "maturity_epf_corpus", label: "Projected EPF Corpus", format: "inr" }
    ]
  },
  // 27. Take-Home Salary (Rule-Dependent)
  {
    slug: "take-home-salary",
    category: "rule_dependent",
    popular: true,
    title: "Take-Home Salary (CTC to In-Hand) Calculator",
    description: "Break down Annual CTC into Gross Salary, Employer/Employee EPF, Professional Tax, Income Tax, and Monthly Take-Home.",
    endpoint: "/calculate/take-home-salary",
    lessonSlug: "decoding-your-ctc-and-payslip",
    topicId: "taxation",
    glossary: ["ctc", "take_home_pay", "professional_tax", "epf"],
    workedExample: "A ₹12,00,000 CTC under FY 2025-26 New Regime pays ₹0 slab tax (via Sec 87A) and credits ~₹90,200/month after EPF & PT.",
    faqs: [{ q: "Why is Employer EPF subtracted from CTC?", a: "Employer EPF is part of CTC but deposits into your UAN account rather than your monthly bank transfer." }],
    fields: [
      { key: "financial_year", label: "Financial Year", unit: "", type: "select", default: "2025-26", options: [{ value: "2025-26", label: "FY 2025-26" }, { value: "2024-25", label: "FY 2024-25" }] },
      { key: "regime", label: "Tax Regime", unit: "", type: "select", default: "new", options: [{ value: "new", label: "New Regime" }, { value: "old", label: "Old Regime" }] },
      { key: "annual_ctc", label: "Annual CTC", unit: "₹", type: "number", default: 1200000, min: 100000, max: 100000000, step: 25000, slider: true },
      { key: "basic_percent_of_ctc", label: "Basic % of CTC", unit: "%", type: "number", default: 40, min: 15, max: 75, step: 5 },
      { key: "monthly_professional_tax", label: "Monthly Prof. Tax", unit: "₹", type: "number", default: 200, min: 0, max: 2500, step: 50 }
    ],
    kpis: [
      { key: "gross_salary", label: "Gross Annual Salary", format: "inr" },
      { key: "annual_employee_epf", label: "Annual Employee EPF", format: "inr" },
      { key: "annual_income_tax", label: "Annual Income Tax", format: "inr" },
      { key: "annual_take_home", label: "Annual Take-Home", format: "inr" },
      { key: "monthly_take_home", label: "Monthly In-Hand", format: "inr" }
    ]
  }
];
