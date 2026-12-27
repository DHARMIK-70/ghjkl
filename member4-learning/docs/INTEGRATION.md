# Cross-Module Integration Guide (Member 1, Member 2, Member 3)

## Member 1 (Core Shell & Auth)
- **Frontend Mounting:** Member 1 loads `http://localhost:8003/frontend/module.js` and calls `mount(container, context)` / `unmount()` for routes:
  - `/calculators`, `/calculators/:type`
  - `/simulator`
  - `/learn`, `/learn/:topic`
  - `/quiz`, `/quiz/:topic`
  - `/knowledge-score`
- **Auth Verification:** Protected endpoints validate `Authorization: Bearer <token>` via `GET {CORE_API_BASE}/auth/me` and fetch optional profile context via `GET {CORE_API_BASE}/profile`.
- **Dashboard:** Member 1 fetches `GET {LEARNING_API_BASE}/dashboard` returning `knowledge_score`, `completed_lessons`, `streak`, `daily_fact`, `continue_learning`, `recommended_lesson`.
- **Admin:** Member 1 admin shell may call `/api/v1/learning/admin/*` with a staff/admin Bearer token.

## Member 2 (AI News & Tutor)
- **News-to-Quiz:** `POST /api/v1/learning/quiz/news/{article_id}` calls `GET {AI_API_BASE}/news/{article_id}/facts` and optionally `POST {AI_API_BASE}/quiz/wording`, validating every question against supplied facts.
- **Shared Demo Scenario (Article 123):** Supports `/quiz/interest_rates?article_id=123` (25 bps = 0.25%) and `/calculators/emi?rate=8.5&change=0.25` (₹5,00,000 over 60 months).
- **Glossary Fast Lookup:** Member 2 can call `GET {LEARNING_API_BASE}/glossary/{term}?language=en|hi|gu`. Returns `404 GLOSSARY_TERM_NOT_FOUND` when absent.
- **AI Chat Context:** Learning Zone & Calculators trigger `context.openChat({ type: "lesson" | "calculator", ... })`.
