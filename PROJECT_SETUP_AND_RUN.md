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
**Phase 11 — User Platform: COMPLETE**

- User authentication: register, login, profile management
- User data isolation: users cannot access another user's watchlists, conversations, saved reports or personal data
- Watchlists: create, list, get, update, delete (user-isolated)
- Chat persistence: sessions and messages (user-isolated)
- All authorization enforced on the backend
- Backend tests (124 passing)
- Frontend tests (15 passing)
- Docker Compose (MongoDB)
- Documentation
**Phase 12 — Production Readiness: COMPLETE**

- Security middleware: security headers, request size limiting, request ID tracking
- Security headers: X-Frame-Options, X-Content-Type-Options, X-XSS-Protection, CSP, HSTS
- Request size limiting (10 MB max)
- Request ID tracking for distributed tracing
- Production deployment documentation
- Backup strategy documentation
- Configuration management guide
- Cloud readiness checklist
- Performance testing guidelines
- Security review checklist
- Backend tests (124 passing)
- Frontend tests (15 passing)
- Docker Compose (MongoDB)
- Documentation
