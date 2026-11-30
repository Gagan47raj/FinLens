# FinLens AI — API Documentation

Base URL (development): `http://localhost:8000`
API version prefix: `/api/v1`

## Health

### GET /api/v1/health
Returns API status and database connectivity.

**Response (200):**
```json
{
  "status": "ok",
  "version": "0.1.0",
  "environment": "development",
  "database": "connected",
  "services": {
    "api": "ok",
    "mongodb": "connected",
    "chromadb": "not_configured"
  }
}
```

## Companies

### POST /api/v1/companies/seed
Seed the initial ten-company master into the database. Idempotent — existing
tickers are skipped.

**Response (201):** Array of inserted companies `{ id, company_id, name, ticker }`.

### GET /api/v1/companies
List companies with pagination.

**Query params:**
- `skip` (int, ≥0, default 0)
- `limit` (int, 1–200, default 50)
- `is_active` (bool, default true)

**Response (200):**
```json
{
  "items": [ { "id", "company_id", "name", "ticker", "exchange", "sector", ... } ],
  "total": 10,
  "page": 1,
  "page_size": 50,
  "pages": 1
}
```

### GET /api/v1/companies/{ticker}
Get a company by ticker.

**Response (200):** Company object.
**Response (404):** Company not found.

### POST /api/v1/companies
Create a new company.

**Body:** CompanyCreate fields (name, ticker, exchange, sector, industry, etc.)

**Response (201):** Created company.
**Response (400):** Validation error or duplicate ticker.

### PUT /api/v1/companies/{company_id}
Update a company by internal `company_id`.

**Body:** Partial company fields.

**Response (200):** Updated company.
**Response (404):** Not found.

### DELETE /api/v1/companies/{company_id}
Soft-delete a company (sets `is_active = false`).

**Response (204):** Deleted.
**Response (404):** Not found.

## Data Ingestion

### GET /api/v1/ingestion/sources
List all registered data source adapters.

**Response (200):**
```json
[{"name": "sample", "source": "sample"}]
```

### POST /api/v1/ingestion/run
Create and run an ingestion job synchronously.

**Body:**
```json
{
  "source": "sample",
  "company_ticker": "RELIANCE"
}
```

**Response (201):**
```json
{
  "job_id": "...",
  "status": "completed",
  "records_processed": 6,
  "errors": [],
  "message": "..."
}
```

**Response (400):** Unknown source adapter.

### GET /api/v1/ingestion/jobs
List ingestion jobs with pagination and filtering.

**Query params:**
- `source` (string, optional)
- `status` (string, optional): pending/running/completed/failed/cancelled
- `skip` (int, ≥0, default 0)
- `limit` (int, 1–200, default 50)

**Response (200):** Paginated list of ingestion jobs.

### GET /api/v1/ingestion/jobs/{job_id}
Get a single ingestion job by ID.

**Response (200):** Job details.
**Response (404):** Not found.

## Interactive Documentation

Swagger UI: `http://localhost:8000/docs`
ReDoc: `http://localhost:8000/redoc`
OpenAPI spec: `http://localhost:8000/openapi.json`

## Conventions

- All financial figures are linked to a source and reporting period (Phase 2+).
- Missing data is represented as absent/null — never fabricated.
- ISO 8601 datetime strings for timestamps.
- Tickers are case-insensitive on lookup (normalized to uppercase).
