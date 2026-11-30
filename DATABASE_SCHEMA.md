# FinLens AI — Database Schema

MongoDB is the primary database. Data is not stored in a single collection;
each domain has its own collection with indexes, validation, and timestamps.

## Collections

| Collection | Purpose |
|------------|---------|
| companies | Company master (legal name, ticker, sector, ISIN, etc.) |
| securities | Security mapping (source-specific security IDs per company) |
| financial_periods | Reporting periods (FY2024, Q1 FY25, etc.) |
| financial_statements | Raw statement line items (revenue, net profit, etc.) |
| financial_metrics | Computed metrics and ratios |
| documents | Document metadata (annual reports, presentations, transcripts) |
| document_chunks | Chunked text + embedding references |
| earnings_calls | Earnings call metadata |
| announcements | Company announcements/disclosures |
| management_guidance | Extracted management guidance statements |
| guidance_outcomes | Actual outcomes vs guidance |
| risk_signals | Deterministic red-flag signals |
| research_reports | AI-generated research reports |
| users | User accounts (Phase 11) |
| chat_sessions | Conversation sessions (Phase 7/11) |
| chat_messages | Chat messages (Phase 7/11) |
| watchlists | User watchlists (Phase 11) |
| ingestion_jobs | Ingestion pipeline job records |
| data_sources | Source metadata, rate limits, licensing |
| model_usage_logs | LLM/embedding usage tracking |
| audit_logs | Audit trail |

## Financial Data Preservation

Every financial record stores:

- Company (reference)
- Metric name
- Value
- Unit (e.g. INR crore, INR, %, ratio)
- Period (e.g. FY2024)
- Reporting period type (annual / quarterly)
- Statement type (P&L / balance sheet / cash flow)
- Consolidated or standalone
- Source
- Publication date
- Data retrieval date
- Data revision information (where available)

## Company Master (companies collection)

Fields: company_id (unique), name, ticker, exchange, sector, industry, isin,
bse_code, nse_symbol, description, business_overview, key_products_services,
website, is_active, created_at, updated_at.

Indexes:
- Unique index on `company_id`
- Unique index on `ticker` + `exchange`
- Index on `sector`, `industry`, `is_active`

## Security Mapping (securities collection)

Maps a company to source-specific security identifiers (NSE symbol, BSE code,
ISIN). A ticker alone is not treated as a globally unique key.

Fields: company_id, source, source_security_id, source_ticker, created_at.

Indexes:
- Unique index on `company_id` + `source`

## Common Patterns

- All documents include `created_at` and `updated_at` timestamps.
- Pagination supported on list endpoints (skip/limit).
- Soft delete via `is_active` flag where appropriate.
- Data versioning via revision fields on financial records.

## Indexes Summary (Phase 1)

Collection | Indexes
-----------|---------
companies | company_id (unique), ticker+exchange (unique), sector, is_active

## Extensibility

Schemas are designed to be extensible. New fields can be added to existing
collections without breaking prior records (MongoDB is schema-flexible, with
Pydantic validation at the application layer).
