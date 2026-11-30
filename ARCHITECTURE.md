# FinLens AI — Architecture

## Overview

FinLens AI is a **modular monolith** designed as a financial research platform
first and a conversational AI second. The architecture keeps deterministic
financial business logic separate from AI/LLM concerns, ensuring the AI never
becomes the source of arithmetic or financial figures.

## Core Design Principles

- **Modular monolith** — no microservices, Redis, Celery, or Kubernetes unless
  a demonstrated requirement exists (Master Prompt §7).
- **Separation of concerns** — API endpoints (routing) → services (business
  logic) → repositories (database access) → models/schemas (data contracts).
- **Deterministic financial engine** — calculations are implemented and tested
  independently; the LLM is never used for arithmetic.
- **Provider abstraction** — LLM, embedding, and reranking providers are
  abstracted behind interfaces so local (Ollama) and cloud providers can be
  swapped via configuration without touching financial business logic.
- **Company master + security mapping** — a ticker is never assumed to uniquely
  identify a security across all data sources.
- **Source-grounded AI** — every financial figure and citation is traceable to
  a source and reporting period.

## Layered Architecture

```
Request
  │
  ▼
┌─────────────┐
│   API       │  FastAPI routers (app/api/v1/) — versioned, input validation
│   (routes)  │
└─────────────┘
  │
  ▼
┌─────────────┐
│  Services   │  app/services/ — business logic, orchestrates repositories
└─────────────┘
  │
  ▼
┌─────────────┐
│ Repositories│  app/repositories/ — Motor async MongoDB operations only
└─────────────┘
  │
  ▼
┌─────────────┐
│  MongoDB    │  Primary database (collections per domain)
└─────────────┘
```

- **API layer**: Thin. Handles HTTP, validation, authentication (later),
  serialization. No business logic.
- **Service layer**: Contains business rules, coordinates multiple repositories,
  applies domain policies. Testable without FastAPI.
- **Repository layer**: Only database access (CRUD, indexes, queries). No
  business logic.

## Module Map (Planned)

| Module | Purpose | Phase |
|--------|---------|-------|
| A — Company Research | Company profiles, financial overview, announcements | 1–2 |
| B — Financial Engine | Deterministic ratios & growth calculations | 4 |
| C — Data Ingestion | Modular source adapters, pipeline, validation | 3 |
| D — Document Intelligence | PDF extraction, chunking, ChromaDB, hybrid RAG | 5 |
| E — AI Research Assistant | Grounded research workflow, tool calling | 6–7 |
| F — Earnings Call Intelligence | Transcript parsing, guidance extraction | 9 |
| G — Management Promise Tracker | Guidance vs actual outcome tracking | 9 |
| H — Financial Risk Scanner | Deterministic red-flag rules | 10 |
| I — Stock Comparison | Period-aligned comparison tables & charts | 8 |
| J — Natural Language Screener | Safe DSL screening | 10 |
| K — Watchlists | User watchlists, saved reports | 11 |

## LLM Architecture (Phase 6+)

Provider abstraction behind interfaces for chat, structured output,
embeddings, reranking, and tool calling. Configuration via environment
variables (`LLM_PROVIDER`, `LLM_MODEL`, `OLLAMA_BASE_URL`). No API keys in the
frontend; no silent switching to cloud providers.

## Vector Database (ChromaDB)

Used for document embeddings and semantic retrieval (Phase 5). The abstraction
is modular so another vector database can be integrated without rewriting core
logic.

## Data Ingestion (Phase 3)

The ingestion pipeline follows the contract defined in `app/ingestion/base.py`:

```
SourceAdapter.fetch() → validate() → parse() → Pipeline.normalize() →
deduplicate → Pipeline.store()
```

Each stage is independently testable and failures are logged to the
`ingestion_jobs` collection. Source adapters are registered in
`app/services/ingestion.py` and new adapters can be added without modifying
the pipeline core.

A `SampleSourceAdapter` is provided for development and testing. All records
are marked with `source="sample"` and are clearly not real market data. Real
source adapters (NSE, BSE, etc.) require legal review of terms of service,
rate limits, and licensing before integration (see DATA_SOURCES.md).

Every ingested record carries source attribution: source name, source record
identifier, and retrieval timestamp.

## Document Intelligence & RAG (Phase 5)

Documents (annual reports, quarterly results, investor presentations,
earnings transcripts, announcements, disclosures) are processed through a
secure pipeline:

1. **Document acquisition** — File upload with type validation (.pdf, .txt, .md, .html)
2. **PDF extraction** — pdfplumber or PyPDF2 with fallback text decoding
3. **OCR fallback** — Binary decode when PDF libraries unavailable
4. **Prompt injection protection** — Detection and sanitization of
   instructions embedded in documents (never allows retrieved content to
   override system instructions or authorize tools)
5. **Document cleaning** — Whitespace normalization, control char removal
6. **Chunking** — Overlapping segments with page/section tracking
7. **Storage** — MongoDB `documents` and `document_chunks` collections

**RAG (Retrieval-Augmented Generation):**

- **ChromaDB client** — Modular abstraction (`app/ai/rag/chroma.py`) so another
  vector database can be integrated without rewriting core logic
- **Hybrid retrieval** — Vector search (ChromaDB embeddings) + BM25/keyword
  search (MongoDB `$regex`) + metadata filtering (company, ticker, doc type,
  fiscal year, quarter) + result fusion
- **Deterministic reranking** — Heuristic scoring based on query term
  frequency, exact phrase matches, term coverage, document type, and base
  retrieval score (no LLM involvement)
- **Citation generation & validation** — Citations reference actual document
  chunks with page/section info; every citation is validated against the
  database before being returned (fail-safe: invalid citations excluded)

Documents are treated as untrusted content. Prompt injection patterns are
detected and redacted; retrieved documents cannot override system
instructions or authorize tools.

## LLM Integration (Phase 6)

LLM providers are abstracted behind interfaces (`app/ai/llm/base.py`) so the
application can switch between local (Ollama) and cloud models through
configuration without modifying core financial business logic (Master Prompt §9).

**Provider interfaces:**
- **Chat** — conversation with optional tool calling
- **Structured outputs** — JSON schema-constrained generation
- **Embeddings** — text embedding for vector search
- **Reranking** — document relevance re-scoring
- **Tool calling** — function calling for agents

**Providers:**
- **OllamaProvider** — local LLM inference via Ollama (default). Keeps data
  on-prem, no API keys needed, no data leaves the machine.
- **CloudLLMProvider** — cloud adapter (OpenAI-compatible). Only active when
  `LLM_PROVIDER=cloud` is explicitly set. Never silently switches to cloud.

**Service layer** (`app/ai/llm/service.py`):
- Usage tracking to MongoDB (`model_usage_logs`) for auditability
- Health checks, usage statistics
- Timeout handling, retry with exponential backoff, error handling
- API keys never logged, never exposed to frontend

**API endpoints:**
- `POST /api/v1/llm/chat` — chat completion
- `POST /api/v1/llm/chat/structured` — structured JSON output
- `POST /api/v1/llm/embed` — text embeddings
- `POST /api/v1/llm/rerank` — document reranking
- `GET /api/v1/llm/health` — provider health + config (no secrets)
- `GET /api/v1/llm/usage` — usage statistics

## AI Research Assistant (Phase 7)

The AI Research Assistant (`app/ai/agents/research_assistant.py`) orchestrates
the financial research workflow:

1. **Company identification** — Extracts company from query or parameters
   (ticker or company_id)
2. **Financial data retrieval** — Fetches verified statement line items from
   the financial engine
3. **Document retrieval** — Uses hybrid RAG (vector + keyword + metadata
   filtering) to find relevant document chunks
4. **Deterministic calculations** — All arithmetic via FinancialCalculator,
   never the LLM
5. **Tool calling** — LLM can call search_companies, get_company_financials,
   calculate_financial_metric, search_documents
6. **Grounded response generation** — LLM generates response using only
   retrieved data and documents
7. **Citation validation** — All citations validated against actual document
   chunks in the database
8. **Classification** — Response classified into facts, calculations, and
   interpretations
9. **Conversation persistence** — Chat sessions and messages stored in MongoDB
   for chat continuity

**API endpoints:**
- `POST /api/v1/research` — Run research workflow
- `GET /api/v1/research/conversations/{session_id}` — Conversation history
- `GET /api/v1/research/tools` — Available tools
- `GET /api/v1/research/config` — Configuration (no secrets)

**Key guarantees:**
- The LLM never performs arithmetic — all calculations are deterministic
- All citations reference actual document chunks with page/section info
- Missing data is displayed as "Data unavailable" — never fabricated
- No personalized buy/sell recommendations
- Facts, calculations, and interpretations are clearly distinguished

## Stock Comparison (Phase 8)

Period-aligned stock comparison across multiple companies:

- **Comparison APIs** (`app/services/comparison.py`, `app/api/v1/endpoints/comparison.py`):
  - `POST /api/v1/comparison` — Compare multiple companies across metrics and periods
  - `POST /api/v1/comparison/summary` — Single-period summary with min/max/average
  - `GET /api/v1/comparison/metrics` — List available comparison metrics
- **Period alignment**: Companies are compared on the same reporting periods. Missing periods are clearly indicated rather than silently skipped.
- **Metric coverage**: All deterministic financial engine metrics (growth, profitability, debt, cash flow, bank-specific)
- **Summary statistics**: Min, max, average across companies for each metric
- No company data is fabricated — missing values are shown as null/missing

## Earnings Intelligence (Phase 9)

Earnings call intelligence provides management guidance tracking and
earnings analysis:

- **Earnings Call Management** (`app/repositories/earnings.py`):
  - Earnings call metadata (company, period, transcript, publication date)
  - Processing status tracking (pending, processing, completed, failed)
  - Transcript storage and source attribution

- **Management Guidance Extraction** (`app/services/earnings.py`):
  - Rule-based extraction of management guidance statements from transcripts
  - Guidance categories: revenue, margin, growth, capex, etc.
  - Classification: explicit numerical vs qualitative, conditional, aspirational
  - Source attribution: document, page number, statement date

- **Guidance Outcome Tracking**:
  - Track actual outcomes vs management guidance
  - Achievement status: achieved, missed, partially_achieved, pending, withdrawn, unverifiable
  - Does NOT automatically label management as dishonest — considers context,
    changed circumstances, and conditional statements

- **Earnings Summaries**:
  - Rule-based extraction of key figures from transcripts
  - Key figures, key statements, risk indicators
  - Clear data quality and interpretation caveats

- **API Endpoints**:
  - `POST/GET/PUT /api/v1/earnings/calls` — earnings call CRUD
  - `POST /api/v1/earnings/calls/{id}/process` — process call, extract guidance, generate summary
  - `POST/GET/PUT /api/v1/earnings/guidance` — management guidance CRUD
  - `POST/GET /api/v1/earnings/guidance/outcomes` — guidance outcome tracking
  - `GET /api/v1/earnings/guidance-outcome/{guidance_id}` — outcome by guidance
  - `GET /api/v1/earnings/summary/{company_id}/{fy}/{q}` — earnings summary

## Financial Risk Scanner (Phase 10)

Rule-based financial red flag detection — all deterministic, no LLM involvement:

- **Risk Signal Detection** (`app/services/risk.py`):
  - Receivables growing faster than revenue
  - Declining operating cash flow
  - Poor cash conversion (< 0.5)
  - Debt increasing significantly (> 50% YoY)
  - Deteriorating interest coverage (< 2.0)
  - Margin compression (> 5% decline)
  - Inventory accumulation (inventory growing faster than revenue)
  - Declining profitability (> 10% decline)
  - Increasing working capital requirements (> 20% YoY)

- **Risk Signal APIs**:
  - `POST /api/v1/risk/detect` — Run risk detection for a company
  - `GET /api/v1/risk/signals` — List risk signals with filtering
  - `GET /api/v1/risk/signals/{id}` — Get a risk signal by ID

- **Screening DSL**:
  - Rule types: comparison, trend, cross-metric, sector, compound
  - Operators: gt, lt, gte, lte, eq, ne, contains, in, not_in, trend_up, trend_down
  - All rules validated before execution — no arbitrary database queries

- **Screening APIs**:
  - `POST /api/v1/screening/validate` — Validate a screening specification
  - `POST /api/v1/screening/run` — Run screening against company data
  - `GET /api/v1/screening/rules` — List available screening rules
  - `GET /api/v1/screening/operators` — List available operators and rule types

- **Key guarantees**:
  - Risk signals are potential indicators, NOT fraud determinations
  - No company data is fabricated — missing values are shown as null/missing
  - All screening conditions are validated before execution

## User Platform (Phase 11)

User platform features including authentication, watchlists, and chat persistence:

- **Authentication** (`app/services/user.py`):
  - User registration with email/password
  - Login with password verification
  - User profile management
  - Password hashing with salted SHA-256

- **Watchlists**:
  - Create, list, get, update, delete watchlists
  - Each watchlist belongs to a single user (user_id)
  - User isolation: users cannot access another user's watchlists

- **Chat Persistence**:
  - Chat sessions with title and archived status
  - Chat messages with role (user/assistant), content, and citations
  - Sessions and messages belong to a specific user
  - User isolation: users cannot access another user's conversations

- **API Endpoints**:
  - `POST/GET /api/v1/auth/register` — user registration
  - `POST /api/v1/auth/login` — user authentication
  - `GET /api/v1/auth/me` — current user profile
  - `GET/PUT/DELETE /api/v1/users/{user_id}` — user management (authenticated)
  - `POST/GET/PUT/DELETE /api/v1/watchlists` — watchlist CRUD
  - `POST/GET/PUT/DELETE /api/v1/chat/sessions` — chat session CRUD
  - `POST/GET /api/v1/chat/sessions/{session_id}/messages` — chat message CRUD

- **User Isolation**:
  - All endpoints validate that the requesting user owns the resource
  - Users cannot access another user's watchlists, sessions, or messages
  - Authorization enforced on the backend, not frontend

## Security

- Environment-variable configuration; secrets never hardcoded or logged.
- CORS configured via `BACKEND_CORS_ORIGINS`.
- Input validation via Pydantic schemas.
- User data isolation enforced on the backend (Phase 11).
- Prompt injection protection for retrieved documents (Phase 5).

See [SECURITY.md](./SECURITY.md).

## Data Accuracy

Every financial figure preserves: company, metric, value, unit, period,
reporting period type, statement type, consolidated/standalone, source,
publication date, retrieval date, and revision info. Missing data is displayed
as "Data unavailable" — never fabricated.

See [DATABASE_SCHEMA.md](./DATABASE_SCHEMA.md).

## Production Readiness (Phase 12)

### Security Hardening

- **Security Headers**: X-Frame-Options, X-Content-Type-Options, X-XSS-Protection, Content-Security-Policy, Referrer-Policy, Permissions-Policy, HSTS
- **Request Size Limiting**: 10 MB maximum request body size
- **Request ID Tracking**: Unique request ID for distributed tracing and debugging
- **Input Validation**: All API inputs validated via Pydantic schemas
- **CORS Configuration**: Configurable allowed origins via `BACKEND_CORS_ORIGINS`

### Production Deployment

- **Database**: MongoDB 7.x with replica sets for high availability
- **Vector DB**: ChromaDB (optional, for RAG features)
- **Backend**: FastAPI with multiple workers behind load balancer
- **Frontend**: Static React build served via CDN or web server
- **SSL/TLS**: Required for all production traffic
- **Secrets Management**: Environment variables or secrets manager (AWS Secrets Manager, Azure Key Vault, etc.)

### Backup Strategy

- **MongoDB**: Daily full backups via `mongodump`, weekly/monthly retention
- **Application Code**: Version-controlled in Git
- **Configuration**: Environment variables stored in secrets manager
- **Restore Testing**: Regular restore drills recommended

### Monitoring & Observability

- **Health Endpoints**: `/api/v1/health`, `/api/v1/llm/health`
- **Usage Tracking**: LLM usage logs in MongoDB (`model_usage_logs`)
- **Error Logging**: Application errors logged with context (no secrets)
- **Performance Metrics**: Request latency, throughput, error rates

### Cloud Readiness

- **Containerization**: Docker support for all components
- **Orchestration**: Kubernetes manifests available for multi-node deployment
- **Cloud Providers**: AWS, GCP, Azure compatible
- **Managed Services**: MongoDB Atlas, cloud LLM providers supported
