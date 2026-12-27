# Member 4 Architecture

## Folder Layout
- `backend/main.py` — FastAPI app, CORS, static `/frontend/` mount, unified error handlers
- `backend/config.py` — Pydantic settings (`SERVICE_PORT=8003`, DB, service URLs, `DEMO_AUTH_MODE`)
- `backend/database.py` — SQLAlchemy 2.0 engine & `SessionLocal` (MySQL 8 `utf8mb4` + SQLite test support)
- `backend/models/learning.py` — All 23 `learn_*` ORM models using `DECIMAL` for monetary amounts and UTC timestamps
- `backend/schemas/` — Strict Pydantic request validation schemas
- `backend/services/` — Deterministic calculation engine (27 tools), What-If simulator (7 flows + stress test), Member 1 Core auth verification, Member 2 News-to-Quiz client, knowledge score & IST streak engine
- `backend/repositories/` — Parameterized SQLAlchemy queries
- `backend/routes/` — REST endpoints under `/api/v1/learning` + `/health`
- `backend/utils/` — `Decimal` math, INR Indian numbering, IST (`UTC+05:30`) rollover, SmartMoney JSON envelope
- `database/` — MySQL 8 DDL (`schema.sql`), migration script, idempotent seeder & multilingual content (`en`, `hi`, `gu`)
- `frontend/` — Shell-mountable ES6 module (`module.js`, `module.css`, `standalone.html`, `i18n/{en,hi,gu}.json`, `js/*`)
- `tests/` — Pytest suite for formulas, edge cases, auth, user isolation, quiz secrecy, and DB integrity
