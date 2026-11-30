# FinLens AI — Data Sources

## Verified / Seeded (Phase 1)

The initial ten-company universe is seeded from public reference data
(company name, ticker, ISIN, BSE code, NSE symbol, sector, industry, website).
These are reference identifiers, not market data. No market prices or financial
figures are ingested in Phase 1.

## Sample Data (Phase 3)

A `SampleSourceAdapter` is available for pipeline development and testing.
All records are marked with `source="sample"` and are NOT connected to any
real market data source. This adapter is used to validate the ingestion
pipeline before real sources are integrated.

## Document Sources (Phase 5)

Documents can be uploaded directly through the API
(`POST /api/v1/documents/upload`). Supported file types: PDF, TXT, MD, HTML.
Uploaded documents are processed through the secure document pipeline
(extraction, cleaning, chunking, prompt injection protection) and stored in
MongoDB with ChromaDB-ready metadata for vector retrieval.

No documents are automatically scraped from external sources. All document
ingestion is user-initiated, ensuring compliance with source terms of service
and licensing (see Master Prompt §3/C).

## Planned Sources (Phase 3+)

Possible sources for financial data ingestion:

- NSE disclosures (nseindia.com)
- BSE disclosures (bseindia.com)
- Company investor relations websites
- Annual reports
- Quarterly results
- Earnings presentations
- Earnings transcripts
- Licensed market data providers

## Source Adapters

Each source adapter implements a clear contract (fetch → validate → parse →
normalize → deduplicate → store → attribute → log → retry).

## Legal & Licensing (IMPORTANT)

Never assume publicly accessible data is automatically permitted for commercial
reuse. Before implementing production data collection from any source:

1. Review the source's terms of service.
2. Check rate limits and access restrictions.
3. Confirm licensing allows the intended use.
4. Do not bypass CAPTCHAs, authentication, anti-bot protections, or access
   restrictions.

Initially, the pipeline implements a limited set of verified sources and
sample datasets where required. Production ingestion requires legal review of
each data source.

## Data Attribution

Every ingested record stores: source, publication date, data retrieval date,
and revision information. All figures are traceable to their source.
