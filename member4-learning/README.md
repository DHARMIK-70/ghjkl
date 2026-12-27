# SmartMoney — Member 4: Financial Learning, Calculators & Gamification

**Tagline:** *From Financial News to Financial Knowledge.*
**Service:** `member4-learning` | **Port:** `8003` | **API Prefix:** `/api/v1/learning` | **DB Ownership:** `learn_*` tables in `smartmoney` (`utf8mb4`)

## Quick Start

1. **Create virtual environment & install dependencies**
   ```powershell
   cd member4-learning
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. **Configure environment**
   ```powershell
   Copy-Item .env.example .env
   ```
   - For MySQL 8: set `DATABASE_URL=mysql+pymysql://user:pass@localhost:3306/smartmoney?charset=utf8mb4`
   - For standalone local testing without Member 1 running: set `DEMO_AUTH_MODE=true` in `.env` (keep `false` in production).
3. **Initialize database & seed content**
   ```powershell
   python database/migrate.py
   ```
4. **Start FastAPI service (Port 8003)**
   ```powershell
   uvicorn backend.main:app --host 0.0.0.0 --port 8003 --reload
   ```
5. **Open standalone frontend**
   - Visit `http://localhost:8003/frontend/standalone.html`

## Running Tests
```powershell
pytest -v
```

## Documentation
- [Architecture Overview](docs/ARCHITECTURE.md)
- [Database Schema (23 `learn_*` tables)](docs/DATABASE.md)
- [API Contracts & Examples](docs/API_CONTRACTS.md)
- [Calculation Formulas & Rules](docs/CALCULATION_FORMULAS.md)
- [Cross-Module Integration Guide](docs/INTEGRATION.md)
