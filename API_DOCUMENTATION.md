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

## Documents

### POST /api/v1/documents/upload
Upload and process a financial document (PDF, TXT, MD, HTML).

**Form fields:**
- `file` (file): Document file
- `company_id` (string): Internal company ID
- `ticker` (string): Company ticker
- `title` (string): Document title
- `document_type` (string, default "annual_report"): annual_report, quarterly_results, investor_presentation, earnings_transcript, corporate_announcement, financial_disclosure
- `financial_year` (int, optional)
- `quarter` (int, optional)
- `publication_date` (string, optional, ISO 8601)
- `source` (string, default "upload")

**Response (201):**
```json
{
  "document_id": "...",
  "chunks_created": 5,
  "success": true,
  "warnings": []
}
```

**Response (400):** Validation error or processing failure.
**Response (415):** Unsupported file type.

### GET /api/v1/documents
List documents with pagination and filtering.

**Query params:**
- `company_id` (string, optional)
- `ticker` (string, optional)
- `document_type` (string, optional)
- `status` (string, optional): pending, processing, indexed, failed
- `skip` (int, ≥0, default 0)
- `limit` (int, 1–200, default 50)

**Response (200):** Paginated list of documents.

### GET /api/v1/documents/{document_id}
Get a document by ID with its chunks.

**Response (200):** Document details with chunks array.
**Response (404):** Not found.

## RAG (Retrieval-Augmented Generation)

### POST /api/v1/rag/search
Search financial documents using hybrid retrieval (vector + keyword +
metadata filtering) with deterministic reranking and validated citations.

**Query params:**
- `query` (string): Natural language search query
- `company_id` (string, optional)
- `ticker` (string, optional)
- `document_type` (string, optional)
- `financial_year` (int, optional)
- `quarter` (int, optional)
- `top_k` (int, 1–50, default 10)
- `include_citations` (bool, default true)

**Response (200):**
```json
{
  "query": "...",
  "results": [
    {
      "content": "...",
      "score": 0.85,
      "source": "upload",
      "document_id": "...",
      "chunk_id": "...",
      "page_number": 42,
      "section": "Risk Factors",
      "company_id": "REL001",
      "ticker": "RELIANCE",
      "metadata": {}
    }
  ],
  "total_found": 5,
  "citations": [
    {
      "document_id": "...",
      "document_title": "...",
      "document_type": "...",
      "company_id": "...",
      "ticker": "...",
      "page_number": 42,
      "section": "...",
      "content_snippet": "...",
      "confidence": 0.85,
      "source": "..."
    }
  ]
}
```

### GET /api/v1/rag/citations/validate
Validate that a citation references an actual document chunk.

**Query params:**
- `document_id` (string): Document ID
- `page_number` (int, optional)
- `section` (string, optional)

**Response (200):**
```json
{
  "valid": true,
  "document_id": "...",
  "chunk_id": "...",
  "content": "...",
  "page_number": 42,
  "section": "..."
}
```

## LLM Integration

### POST /api/v1/llm/chat
Generate a chat completion via the configured LLM provider (Ollama or cloud).

**Body:**
```json
{
  "messages": [
    {"role": "user", "content": "What is ROE?"}
  ],
  "temperature": 0.7,
  "max_tokens": 500
}
```

**Response (200):**
```json
{
  "content": "...",
  "model": "llama3.2",
  "provider": "ollama",
  "usage": {
    "prompt_tokens": 10,
    "completion_tokens": 20,
    "total_tokens": 30
  },
  "finish_reason": "stop",
  "latency_ms": 500,
  "request_id": "..."
}
```

### POST /api/v1/llm/chat/structured
Generate structured output matching a JSON schema.

**Body:**
```json
{
  "messages": [{"role": "user", "content": "Extract ROE as a number"}],
  "output_schema": {
    "type": "object",
    "properties": {
      "roe": {"type": "number"}
    },
    "required": ["roe"]
  }
}
```

### POST /api/v1/llm/embed
Generate embeddings for a list of texts.

**Body:**
```json
{
  "texts": ["Revenue grew 15% YoY", "Net profit declined 5%"]
}
```

### POST /api/v1/llm/rerank
Rerank documents by relevance to a query.

**Body:**
```json
{
  "query": "revenue growth",
  "documents": ["Doc 1 text", "Doc 2 text"],
  "top_n": 5
}
```

### GET /api/v1/llm/health
Check LLM provider health and configuration status (no secrets exposed).

**Response (200):**
```json
{
  "provider": "ollama",
  "model": "llama3.2",
  "healthy": true,
  "is_cloud": false,
  "is_ollama": true,
  "config": {
    "provider": "ollama",
    "model": "llama3.2",
    "is_cloud": false,
    "is_ollama": true,
    "timeout": 60,
    "max_retries": 3,
    "temperature": 0.7,
    "usage_tracking": true,
    "cloud_api_key_configured": false
  }
}
```

### GET /api/v1/llm/usage
Get LLM usage statistics for auditability.

**Query params:**
- `days` (int, 1–365, default 30)

**Response (200):** Usage statistics by provider, model, and operation.

## AI Research Assistant

### POST /api/v1/research
Run the AI research assistant for a financial research query.

The assistant identifies the company, retrieves verified financial data,
retrieves relevant documents via hybrid RAG, generates a grounded response
with citations, validates all citations, and distinguishes facts from
calculations from interpretations.

**Body:**
```json
{
  "query": "Why has Reliance's profitability declined?",
  "session_id": "optional_session_id",
  "company_id": "optional_company_id",
  "ticker": "RELIANCE"
}
```

**Response (200):**
```json
{
  "session_id": "...",
  "company": {
    "id": "...",
    "company_id": "REL001",
    "name": "Reliance Industries Limited",
    "ticker": "RELIANCE",
    "sector": "Energy",
    "industry": "Oil & Gas"
  },
  "response": "Grounded research answer with citations [1]...",
  "citations": [
    {
      "document_id": "...",
      "document_title": "...",
      "document_type": "...",
      "company_id": "...",
      "ticker": "...",
      "page_number": 42,
      "section": "...",
      "content_snippet": "...",
      "confidence": 0.85,
      "source": "..."
    }
  ],
  "facts": ["Reliance's revenue was 100000 INR_CR [1]"],
  "calculations": ["Net profit margin is 15%"],
  "interpretations": ["The company faces margin pressure"],
  "financial_data": {...},
  "documents_retrieved": 3
}
```

### GET /api/v1/research/conversations/{session_id}
Get conversation history for a research session.

**Query params:**
- `limit` (int, 1–200, default 50)

**Response (200):**
```json
{
  "session_id": "...",
  "messages": [
    {
      "id": "...",
      "role": "user",
      "content": "...",
      "company_id": "...",
      "citations": [],
      "created_at": "..."
    }
  ]
}
```

### GET /api/v1/research/tools
Get the list of tools available to the research assistant.

**Response (200):**
```json
{
  "tools": [
    {
      "name": "search_companies",
      "description": "...",
      "parameters": {...}
    }
  ],
  "count": 4
}
```

### GET /api/v1/research/config
Get the research assistant configuration (no secrets).

**Response (200):**
```json
{
  "llm_provider": "ollama",
  "llm_model": "llama3.2",
  "is_cloud": false,
  "is_ollama": true,
  "temperature": 0.7,
  "max_retries": 3,
  "timeout": 60,
  "usage_tracking": true,
  "cloud_api_key_configured": false
}
```

## Stock Comparison

### POST /api/v1/comparison
Compare multiple companies across metrics and periods. Comparison is period-aligned.

**Body:**
```json
{
  "company_ids": ["REL001", "TCS001"],
  "metric_names": ["revenue_growth_yoy", "net_profit_margin", "roe"],
  "period_type": "annual",
  "limit_periods": 5
}
```

**Response (200):**
```json
{
  "comparisons": {
    "net_profit_margin": {
      "REL001": {
        "FY2024": {
          "value": 15.0,
          "unit": "PERCENT",
          "validation_status": "verified",
          "formula": "(net_profit / revenue) * 100"
        }
      },
      "TCS001": {
        "FY2024": {
          "value": 18.5,
          "unit": "PERCENT",
          "validation_status": "verified",
          "formula": "(net_profit / revenue) * 100"
        }
      }
    }
  },
  "periods": ["FY2024"],
  "companies": {
    "REL001": {"name": "Reliance Industries Limited", "ticker": "RELIANCE", ...},
    "TCS001": {"name": "TCS", "ticker": "TCS", ...}
  },
  "metrics": {
    "net_profit_margin": {"name": "net_profit_margin", "description": "Net Profit Margin (%)"}
  },
  "alignment_notes": []
}
```

### POST /api/v1/comparison/summary
Get a summary comparison for a single period across companies.

**Body:**
```json
{
  "company_ids": ["REL001", "TCS001"],
  "metric_names": ["roe"],
  "period": "FY2024"
}
```

**Response (200):**
```json
{
  "period": "FY2024",
  "companies": {...},
  "values": {...},
  "summary": {
    "roe": {
      "min": 15.0,
      "max": 25.0,
      "average": 20.0,
      "count": 2,
      "unit": "PERCENT"
    }
  }
}
```

### GET /api/v1/comparison/metrics
List all available comparison metrics with descriptions.

## Earnings Intelligence

### POST /api/v1/earnings/calls
Create an earnings call record.

**Body:**
```json
{
  "company_id": "REL001",
  "ticker": "RELIANCE",
  "call_type": "quarterly",
  "fiscal_year": 2024,
  "quarter": 1,
  "call_date": "2024-04-25T10:00:00Z",
  "transcript_url": "https://example.com/transcript.pdf",
  "transcript_source": "company_ir"
}
```

### GET /api/v1/earnings/calls
List earnings calls with pagination and filtering.

**Query params:**
- `company_id` (string, optional)
- `call_type` (string, optional): "quarterly" or "annual"
- `fiscal_year` (int, optional)
- `is_processed` (bool, optional)
- `skip` (int, ≥0, default 0)
- `limit` (int, 1–200, default 50)

### GET /api/v1/earnings/calls/{call_id}
Get an earnings call by ID.

### PUT /api/v1/earnings/calls/{call_id}
Update an earnings call record.

### POST /api/v1/earnings/calls/{call_id}/process
Process an earnings call: extract management guidance and generate earnings summary.

Uses rule-based extraction — does not use the LLM for arithmetic.

**Body:**
```json
{
  "call_id": "...",
  "extract_guidance": true,
  "generate_summary": true
}
```

### POST /api/v1/earnings/guidance
Create a management guidance statement.

### GET /api/v1/earnings/guidance
List management guidance statements.

**Query params:**
- `company_id` (string, optional)
- `guidance_category` (string, optional): revenue, margin, growth, capex, etc.
- `skip` (int, ≥0, default 0)
- `limit` (int, 1–200, default 50)

### GET /api/v1/earnings/guidance/{guidance_id}
Get a management guidance statement by ID.

### PUT /api/v1/earnings/guidance/{guidance_id}
Update a management guidance statement.

### POST /api/v1/earnings/guidance/outcomes
Create a guidance outcome record (actual vs expected).

### GET /api/v1/earnings/guidance/outcomes
List guidance outcomes.

**Query params:**
- `company_id` (string, optional)
- `achievement_status` (string, optional): achieved, missed, partially_achieved, pending, withdrawn, unverifiable
- `skip` (int, ≥0, default 0)
- `limit` (int, 1–200, default 50)

### GET /api/v1/earnings/guidance/outcomes/{outcome_id}
Get a guidance outcome by ID.

### GET /api/v1/earnings/guidance-outcome/{guidance_id}
Get the outcome for a specific guidance statement.

### GET /api/v1/earnings/summary/{company_id}/{fiscal_year}/{quarter}
Get earnings summary for a company period.

Returns key figures extracted from transcript using rule-based pattern matching.
Clearly distinguished from verified financial statement data.

## Risk Scanner

### POST /api/v1/risk/detect
Run financial risk detection for a company.

**Body:**
```json
{
  "company_id": "REL001",
  "ticker": "RELIANCE",
  "financial_data": {
    "receivables_growth_yoy": 25.0,
    "revenue_growth_yoy": 10.0,
    "operating_cash_flow_growth_yoy": 10.0,
    "cash_conversion": 0.8,
    "debt_growth_yoy": 10.0,
    "interest_coverage_ratio": 5.0,
    "net_profit_margin_change_yoy": 2.0,
    "inventory_growth_yoy": 5.0,
    "net_profit_growth_yoy": 8.0,
    "working_capital_change_yoy": 5.0
  },
  "sector": "Energy",
  "source": "risk_engine"
}
```

**Response (200):**
```json
{
  "company_id": "REL001",
  "ticker": "RELIANCE",
  "signals_detected": 1,
  "signals": [
    {
      "company_id": "REL001",
      "ticker": "RELIANCE",
      "signal_name": "Receivables growing faster than revenue",
      "severity": "medium",
      "rule": "receivables_growth > revenue_growth",
      "rule_type": "cross_metric",
      "value": 25.0,
      "threshold": 10.0,
      "unit": "PERCENT",
      "confidence": 0.7,
      "status": "active",
      "detection_date": "2026-01-15T10:00:00Z",
      "explanation": "Receivables grew 25.0% YoY while revenue grew 10.0% YoY..."
    }
  ]
}
```

### GET /api/v1/risk/signals
List risk signals with pagination and filtering.

**Query params:**
- `company_id` (string, optional)
- `ticker` (string, optional)
- `signal_name` (string, optional)
- `severity` (string, optional): low, medium, high, critical
- `status` (string, optional): active, resolved, dismissed, under_review
- `skip` (int, ≥0, default 0)
- `limit` (int, 1–200, default 50)

### GET /api/v1/risk/signals/{signal_id}
Get a risk signal by ID.

## Screening

### POST /api/v1/screening/validate
Validate a screening specification without executing it.

**Body:**
```json
{
  "name": "High ROCE screen",
  "description": "Companies with ROCE above 20%",
  "rules": [
    {
      "rule_type": "comparison",
      "operator": "gt",
      "metric_name": "roce",
      "threshold_value": 20.0,
      "threshold_unit": "PERCENT"
    }
  ],
  "compound_operator": "AND",
  "limit": 10,
  "offset": 0
}
```

### POST /api/v1/screening/run
Run a screening specification against company data.

**Body:**
```json
{
  "name": "High ROCE screen",
  "rules": [
    {
      "rule_type": "comparison",
      "operator": "gt",
      "metric_name": "roce",
      "threshold_value": 20.0,
      "threshold_unit": "PERCENT"
    }
  ],
  "compound_operator": "AND",
  "limit": 10,
  "offset": 0
}
```

### GET /api/v1/screening/rules
List available screening rules.

### GET /api/v1/screening/operators
List all available screening operators and rule types.

## User Platform

### Authentication

### POST /api/v1/auth/register
Register a new user account.

**Body:**
```json
{
  "email": "user@example.com",
  "username": "user1",
  "password": "securepass123",
  "full_name": "User One"
}
```

**Response (201):**
```json
{
  "message": "User registered successfully",
  "user": {
    "id": "...",
    "email": "user@example.com",
    "username": "user1",
    "role": "user",
    "is_active": true,
    "is_verified": false,
    "created_at": "..."
  }
}
```

### POST /api/v1/auth/login
Authenticate a user.

**Body:**
```json
{
  "email": "user@example.com",
  "password": "securepass123"
}
```

**Response (200):**
```json
{
  "message": "Login successful",
  "user": {
    "id": "...",
    "email": "user@example.com",
    "username": "user1",
    "role": "user"
  }
}
```

### GET /api/v1/auth/me
Get current user profile.

**Query params:**
- `user_id` (string): Current user ID

### GET /api/v1/users/{user_id}
Get a user by ID. Users can only access their own profile unless admin.

### PUT /api/v1/users/{user_id}
Update a user. Users can only update themselves unless admin.

### DELETE /api/v1/users/{user_id}
Soft-delete a user. Users can only delete themselves unless admin.

### Watchlists

### POST /api/v1/watchlists
Create a new watchlist.

**Query params:**
- `user_id` (string): Current user ID

**Body:**
```json
{
  "name": "Tech Stocks",
  "description": "Tech companies to watch",
  "company_ids": ["REL001", "TCS001"]
}
```

### GET /api/v1/watchlists
List watchlists for a user.

**Query params:**
- `user_id` (string): Current user ID
- `skip` (int, ≥0, default 0)
- `limit` (int, 1–200, default 50)

### GET /api/v1/watchlists/{watchlist_id}
Get a watchlist by ID. User isolation enforced.

**Query params:**
- `user_id` (string): Current user ID

### PUT /api/v1/watchlists/{watchlist_id}
Update a watchlist. User isolation enforced.

### DELETE /api/v1/watchlists/{watchlist_id}
Delete a watchlist. User isolation enforced.

### Chat Sessions

### POST /api/v1/chat/sessions
Create a new chat session for a user.

**Query params:**
- `user_id` (string): Current user ID

**Body:**
```json
{
  "title": "My Research Chat"
}
```

### GET /api/v1/chat/sessions
List chat sessions for a user.

**Query params:**
- `user_id` (string): Current user ID
- `skip` (int, ≥0, default 0)
- `limit` (int, 1–200, default 50)
- `is_archived` (bool, optional)

### GET /api/v1/chat/sessions/{session_id}
Get a chat session by ID. User isolation enforced.

**Query params:**
- `user_id` (string): Current user ID

### PUT /api/v1/chat/sessions/{session_id}
Update a chat session. User isolation enforced.

### DELETE /api/v1/chat/sessions/{session_id}
Delete a chat session and all messages. User isolation enforced.

### Chat Messages

### POST /api/v1/chat/sessions/{session_id}/messages
Create a new chat message in a session. User isolation enforced.

**Query params:**
- `session_id` (string): Session ID
- `user_id` (string): Current user ID

**Body:**
```json
{
  "session_id": "...",
  "user_id": "...",
  "role": "user",
  "content": "What is Reliance's ROE?",
  "citations": []
}
```

### GET /api/v1/chat/sessions/{session_id}/messages
List chat messages for a session. User isolation enforced.

**Query params:**
- `session_id` (string): Session ID
- `user_id` (string): Current user ID
- `skip` (int, ≥0, default 0)
- `limit` (int, 1–500, default 100)

## Interactive Documentation

Swagger UI: `http://localhost:8000/docs`
ReDoc: `http://localhost:8000/redoc`
OpenAPI spec: `http://localhost:8000/openapi.json`

## Conventions

- All financial figures are linked to a source and reporting period (Phase 2+).
- Missing data is represented as absent/null — never fabricated.
- ISO 8601 datetime strings for timestamps.
- Tickers are case-insensitive on lookup (normalized to uppercase).
