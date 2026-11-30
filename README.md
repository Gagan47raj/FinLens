# FinLens AI

AI-powered financial research and stock analysis platform for the Indian stock market (NSE/BSE).

FinLens AI helps investors research companies, understand financial statements,
compare stocks, analyse earnings calls, identify financial risk indicators,
track management guidance, and interact with financial information using AI.

> FinLens AI is a financial research platform first and a chatbot second.
> The AI must not fabricate financial figures, ratios, announcements or citations.

## Technology Stack

- **Frontend**: React, Vite, JavaScript, Tailwind CSS, React Router, Axios, Recharts, Lucide React
- **Backend**: Python, FastAPI, Pydantic, Motor (async MongoDB driver)
- **Database**: MongoDB
- **Vector DB**: ChromaDB (Phase 5+)
- **AI**: Ollama (local LLM), configurable cloud provider adapters

## Project Structure

```
finLens/
├── backend/                 # FastAPI modular monolith
│   ├── app/
│   │   ├── main.py          # App factory, middleware, lifespan
│   │   ├── database.py      # Motor async MongoDB connection
│   │   ├── run.py           # Uvicorn entry point
│   │   ├── core/config.py   # Pydantic-settings configuration
│   │   ├── api/v1/          # Versioned REST API (health, companies)
│   │   ├── models/          # Domain data models
│   │   ├── schemas/         # Pydantic API contracts
│   │   ├── repositories/    # Database access layer
│   │   └── services/        # Business logic layer
│   ├── tests/               # pytest unit/integration tests
│   ├── scripts/             # Utility and seeding scripts
│   ├── requirements.txt
│   ├── .env.example
│   ├── .env                 # Local (gitignored)
│   └── README.md
├── frontend/                # React Vite frontend
│   ├── src/
│   │   ├── App.jsx          # Routing
│   │   ├── main.jsx         # Entry point
│   │   ├── index.css        # Tailwind + design system
│   │   ├── components/      # Reusable UI components
│   │   ├── pages/           # Dashboard, CompanyList, CompanyDetail, NotFound
│   │   ├── context/         # ThemeContext (dark/light)
│   │   ├── services/        # Axios API client
│   │   ├── hooks/           # useCompanies
│   │   ├── utils/           # Formatters
│   │   └── tests/           # Vitest tests
│   ├── dist/                # Build output
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   └── postcss.config.js
├── docker-compose.yml       # MongoDB (and ChromaDB later)
├── .gitignore
├── README.md
├── ARCHITECTURE.md
├── DATABASE_SCHEMA.md
├── API_DOCUMENTATION.md
├── PROJECT_SETUP_AND_RUN.md
├── DEVELOPMENT_ROADMAP.md
├── DATA_SOURCES.md
└── SECURITY.md
```

## Initial Stock Universe (10 companies)

| Company | Ticker | Exchange | Sector |
|---------|--------|----------|--------|
| Reliance Industries | RELIANCE | NSE | Energy |
| Tata Consultancy Services | TCS | NSE | Information Technology |
| Infosys | INFY | NSE | Information Technology |
| HDFC Bank | HDFCBANK | NSE | Financials |
| ICICI Bank | ICICIBANK | NSE | Financials |
| Larsen & Toubro | LT | NSE | Industrials |
| ITC | ITC | NSE | Consumer Staples |
| Sun Pharma | SUNPHARMA | NSE | Health Care |
| Bharti Airtel | BHARTIARTL | NSE | Communication Services |
| Asian Paints | ASIANPAINT | NSE | Materials |

A company master + security mapping system ensures a ticker is never assumed to
uniquely identify a security across all data sources.

## Quick Start

See [PROJECT_SETUP_AND_RUN.md](./PROJECT_SETUP_AND_RUN.md) for exact run
instructions.

## Development Roadmap

The project is built in phases. See [DEVELOPMENT_ROADMAP.md](./DEVELOPMENT_ROADMAP.md).

We are currently completing **Phase 1 — Foundation**.

## Legal & Compliance

FinLens AI is a financial research platform. It does not provide personalized
investment advice or buy/sell recommendations. See [SECURITY.md](./SECURITY.md)
and the Master Prompt §12 (Financial and Legal Compliance) before commercial
deployment. Legal review is recommended.

## License

All rights reserved.
