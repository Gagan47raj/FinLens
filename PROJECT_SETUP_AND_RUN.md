# Project Setup and Run

This document reflects the actual state of the Phase 1 implementation.

## Prerequisites (verified on this machine)

- Windows 11
- Python 3.13.4 (compatible with all Phase 1 dependencies — no downgrade needed)
- Node.js 22.16.0 / npm 10.6.0
- Git 2.43.0
- Docker 29.6.2 (Docker Desktop must be running to use docker compose)
- MongoDB 7.0.11 (running locally on port 27017 — confirmed)
- Ollama installed (not required for Phase 1)
- NVIDIA RTX 4050 Laptop GPU, 4 GB VRAM (for later local LLM phases)

## Backend Setup

```powershell
# 1. Navigate to the backend folder
cd C:\Users\gagan\Desktop\finLens\backend

# 2. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy environment configuration
Copy-Item .env.example .env
# (Edit .env if needed; defaults work for local MongoDB on port 27017)
```

### Run the backend

MongoDB must be running on `localhost:27017`. You can use Docker Compose:

```powershell
cd C:\Users\gagan\Desktop\finLens
docker compose up -d mongodb
```

Then start the API:

```powershell
cd C:\Users\gagan\Desktop\finLens\backend
.\.venv\Scripts\Activate.ps1
python run.py
```

The API is available at `http://localhost:8000`:

- Health: `GET http://localhost:8000/api/v1/health`
- Interactive docs: `http://localhost:8000/docs`
- Seed companies: `POST http://localhost:8000/api/v1/companies/seed`
- List companies: `GET http://localhost:8000/api/v1/companies`
- Get a company: `GET http://localhost:8000/api/v1/companies/{ticker}`

### Backend tests

```powershell
.\.venv\Scripts\Activate.ps1
pytest -v
```

## Frontend Setup

```powershell
cd C:\Users\gagan\Desktop\finLens\frontend
npm install
```

### Run the frontend (dev server)

```powershell
npm run dev
```

The frontend runs on `http://localhost:5173` and proxies `/api` requests to
`http://localhost:8000` (configured in `vite.config.js`).

### Build for production

```powershell
npm run build
```

Output goes to `frontend/dist/`.

### Frontend tests

```powershell
npm run test
```

## Environment Configuration

Backend settings live in `backend/.env` (created from `backend/.env.example`).
Key variables:

| Variable | Default | Purpose |
|----------|---------|---------|
| MONGODB_URL | mongodb://localhost:27017 | MongoDB connection URI |
| MONGODB_DB_NAME | finlens_ai | Database name |
| PORT | 8000 | Backend port |
| LLM_PROVIDER | ollama | LLM provider (Phase 6+) |
| LLM_MODEL | llama3.2 | Default model |
| OLLAMA_BASE_URL | http://localhost:11434 | Ollama endpoint |

Never commit `.env`. Secrets are never logged and never exposed to the frontend.

## Verifying the Implementation

1. Start MongoDB (local or via `docker compose up -d mongodb`).
2. Start the backend (`python run.py`).
3. Visit `http://localhost:8000/api/v1/health` — should report `database: connected`.
4. Seed companies: `POST /api/v1/companies/seed` (returns 10 companies).
5. Start the frontend (`npm run dev`) and visit `http://localhost:5173`.
6. Navigate Dashboard → Companies to view the seeded universe.

## Phase Status

**Phase 1 — Foundation: COMPLETE**
**Phase 2 — Data Models: COMPLETE**
**Phase 3 — Data Ingestion: COMPLETE**
**Phase 4 — Financial Engine: COMPLETE**
**Phase 5 — Document Intelligence: COMPLETE**
**Phase 6 — LLM Integration: COMPLETE**
**Phase 7 — AI Research Assistant: COMPLETE**
**Phase 8 — Stock Comparison: COMPLETE**
**Phase 9 — Earnings Intelligence: COMPLETE**
**Phase 10 — Risk Scanner & Screening: COMPLETE**

- Earnings call CRUD: POST/GET/PUT /earnings/calls, POST /earnings/calls/{id}/process
- Management guidance CRUD: POST/GET/PUT /earnings/guidance
- Guidance outcome tracking: POST/GET /earnings/guidance/outcomes, GET /earnings/guidance-outcome/{guidance_id}
- Earnings call processing: transcript parsing, management statement extraction, earnings summary generation
- Rule-based guidance extraction (no LLM arithmetic)
- Bank-specific and industrial metrics both supported
- Missing data clearly indicated, never fabricated
- Does NOT automatically label management as dishonest — considers context
- Financial risk scanner: rule-based red flag detection (receivables vs revenue, OCF decline, cash conversion, debt increase, interest coverage, margin compression, inventory accumulation, profitability decline, working capital increase)
- Risk signal APIs: POST /risk/detect, GET /risk/signals, GET /risk/signals/{id}
- Screening DSL: validated DSL with comparison, trend, cross-metric, sector, compound rules
- Screening APIs: POST /screening/validate, POST /screening/run, GET /screening/rules, GET /screening/operators
- Risk signals are potential indicators, not fraud determinations
- Backend tests (99 passing)
- Frontend tests (15 passing)
- Docker Compose (MongoDB)
- Documentation
