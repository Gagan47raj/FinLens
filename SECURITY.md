# FinLens AI — Security

## Secrets & Configuration

- All configuration is loaded from environment variables via `pydantic-settings`.
- `.env` is gitignored; `.env.example` is committed with safe defaults.
- `SECRET_KEY` must be changed in production (default is a dev placeholder).
- Cloud LLM API keys are never hardcoded and never logged.
- No secrets are exposed to the frontend.

## Input Validation

- All API request bodies validated with Pydantic schemas.
- Path/query parameters validated (types, ranges).
- MongoDB queries use Motor parameterized operations (no raw string
  concatenation → injection-resistant).

## CORS

- `BACKEND_CORS_ORIGINS` controls allowed origins (defaults to localhost
  dev origins). Restrict to production domains before deployment.

## Authentication & Authorization (Phase 11)

- Authentication architecture to be introduced in Phase 11.
- Authorization validated on the backend — frontend authorization is never trusted.
- Users cannot access another user's watchlists, conversations, saved reports,
  or personal data (user data isolation).

## File & Document Security

- File validation on upload (Phase 5).
- Documents treated as untrusted content.
- Protection against document-based prompt injection; retrieved documents
  cannot override system instructions or authorize tools (Phase 5).

## Logging

- Logging excludes sensitive information (API keys, secrets, user PII).
- API errors log status + sanitized message only.
- Audit logs for accountability (planned).

## Rate Limiting

- `RATE_LIMIT_ENABLED` flag available; enable when appropriate (Phase 11+).

## Security Middleware (Phase 12)

- **Security Headers**: X-Frame-Options (DENY), X-Content-Type-Options (nosniff), X-XSS-Protection, Content-Security-Policy, Referrer-Policy, Permissions-Policy, Strict-Transport-Security (HTTPS only)
- **Request Size Limiting**: 10 MB maximum request body size
- **Request ID Tracking**: Unique `X-Request-ID` header for distributed tracing and debugging
- **Input Validation**: All API inputs validated via Pydantic schemas

## Compliance

- Distinguishes company analysis, financial education, factual reporting,
  personalized investment advice, and buy/sell recommendations.
- Avoids automatic personalized buy/sell recommendations and guaranteed returns.
- Legal review recommended before commercial deployment (Master Prompt §12).
