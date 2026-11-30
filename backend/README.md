# FinLens AI Backend

FastAPI-based modular monolith backend for the FinLens AI financial research platform.

## Structure

```
backend/
  app/
    main.py            # FastAPI app factory, middleware, lifespan
    database.py        # Motor async MongoDB connection
    run.py             # Uvicorn entry point
    core/
      config.py        # pydantic-settings configuration
    api/
      v1/
        router.py      # API v1 router assembly
        endpoints.py   # REST endpoints (health, companies)
    models/
      company.py       # Company domain models
    schemas/
      company.py       # API request/response contracts
    repositories/
      company.py       # MongoDB access layer
    services/
      company.py       # Business logic layer
  scripts/             # Utility and seeding scripts
  tests/               # Unit and integration tests
  requirements.txt     # Python dependencies
  .env.example         # Example environment configuration
  .env                 # Local environment (gitignored)
  README.md
```

## Requirements

- Python 3.13+
- MongoDB 7.x (running locally on port 27017, or via Docker Compose)
- Ollama (optional, for LLM features in later phases)

## Setup

```powershell
# Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Copy environment configuration
Copy-Item .env.example .env
# Edit .env as needed
```

## Running

```powershell
# Ensure MongoDB is running on localhost:27017
# Then start the backend
python run.py
```

The API will be available at `http://localhost:8000`.
- Health: `GET http://localhost:8000/api/v1/health`
- Docs: `http://localhost:8000/docs`
- Seed companies: `POST http://localhost:8000/api/v1/companies/seed`
- List companies: `GET http://localhost:8000/api/v1/companies`

## Testing

```powershell
pytest
```

## Configuration

All settings are loaded from `.env` via `pydantic-settings`. See `.env.example`
for all available options. Never commit `.env` to version control.
