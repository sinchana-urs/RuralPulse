# RuralPulse — Karnataka Rural Healthcare Intelligence & Spatial Decision Support Platform

**RuralPulse** is a full-stack spatial decision-support platform built for **Karnataka rural public health administration** across **31 districts, 240 taluks, and 30,771 Local Government Directory (LGD) villages**. It integrates demographic, facility, accessibility, nutrition, and hazard baseline datasets into a deterministic 10-dimensional vulnerability index (`0–100`), human-in-the-loop intervention plans, Mobile Medical Unit (MMU) mission lifecycle tracking, and tamper-evident audit logging.

> **Decision-Support Disclaimer:** Vulnerability indices and recommendations support administrative resource planning and MMU outreach prioritization only. They are **not** clinical diagnoses, and all approvals and dispatch decisions require authorized human officers.

---

## Repository Structure

```text
RuralPulse/
├── backend/                     # FastAPI REST API, RBAC, scoring engine, ETL, audit & CSV services
│   ├── app/
│   │   ├── core/                # 7-role RBAC & jurisdiction isolation (rbac.py), CSV safety (csv_safety.py)
│   │   ├── etl/                 # Modular Extract -> Validate -> Transform -> Load pipeline
│   │   ├── models/              # SQLAlchemy ORM models & Pydantic schemas
│   │   ├── routers/             # 12 versioned FastAPI routers under /api/v1
│   │   ├── services/            # Auth, AuditLogger, 10-D scoring, PHC matcher, demo workflow & weather sync
│   │   ├── config.py            # Environment-driven configuration & production guards
│   │   ├── database.py          # SQLAlchemy session & engine setup (SQLite / PostgreSQL)
│   │   ├── db_migrations.py     # Additive migrations, SQLite audit triggers & demo sync helper
│   │   ├── main.py              # FastAPI app entrypoint, CORS & HTTP security headers
│   │   └── seed_data.py         # Reproducible DB initialization from data/datasets/
│   ├── migrations/              # PostgreSQL + PostGIS DDL (001_postgis_production_schema.sql)
│   ├── scripts/                 # Operational maintenance scripts (recalculate_scores.py)
│   ├── tests/                   # Isolated Pytest test suite (conftest.py + test_*.py)
│   ├── Dockerfile               # Backend container image (port 8008)
│   ├── requirements.txt
│   └── .env.example
├── frontend/                    # Next.js 14 App Router + TypeScript + Tailwind CSS + Leaflet UI
│   ├── src/
│   │   ├── app/                 # 13 App Router pages (dashboard, map, villages, mmu, admin, etc.)
│   │   ├── components/          # Shell guards, Leaflet map component, village detail drawer
│   │   └── lib/                 # Axios client (/api/v1 proxy), AuthContext, TypeScript types
│   ├── Dockerfile
│   ├── next.config.js           # Rewrites /api/v1/* to BACKEND_INTERNAL_URL
│   └── .env.example
├── data/
│   ├── datasets/                # 11 canonical runtime CSV datasets (01_ through 11_)
│   ├── demo/                    # Synthetic evaluation demo CSVs & 99_demo_validation_conflicts.csv
│   ├── raw/                     # Upstream government source CSVs (LGD, HMIS, NFHS-5, RHS)
│   ├── integrated/              # Combined village health profile extract
│   ├── legacy_samples/          # Intermediate/prototype layer CSVs from initial ETL runs
│   └── metadata/                # Data dictionary, quality report, missingness & lineage
├── etl/                         # CLI ETL runner (run_etl.py), demo controller (manage_demo.py) & generators
├── docs/                        # Architecture, Scoring, ETL, Demo, Data Quality, Security, Testing & Deploy guides
├── scripts/proposal/            # Ministerial proposal document generation scripts
├── docker-compose.yml           # Local/VM full-stack orchestration (backend:8008 + frontend:3000)
├── render.yaml                  # Render web service deployment blueprint
└── .env.example                 # Root environment template
```

---

## Core Capabilities & Role Model

RuralPulse enforces **7 backend-verified RBAC roles** with district/taluk/facility jurisdiction isolation:

| Role | Jurisdiction Scope | Operational Capabilities |
| :--- | :--- | :--- |
| `STATE_ADMIN` | Statewide (31 Districts) | Full analytics, recommendation/MMU authorization, user admin, CSV import, audit inspection |
| `STATE_HEALTH_OFFICER` | Statewide (31 Districts) | Analytics, clinical recommendation review, MMU dispatch oversight, alert actions, reports |
| `DHO` | Assigned District | District-locked dashboards, recommendation review, MMU dispatch authorization, alerts, reports |
| `THO` | Assigned Taluk | Taluk-locked dashboards, recommendation review, MMU coordination, alerts, reports |
| `PHC_MO` | Assigned Taluk / Facility (`facility_id`) | Local catchment villages, PHC facility profile, Anganwadi nutrition, local alerts |
| `MMU_COORDINATOR` | Assigned District MMU Fleet | Execution lifecycle (`ASSIGNED -> DISPATCHED -> IN_PROGRESS -> COMPLETED`); cannot self-approve dispatches |
| `SYS_ADMIN` | Statewide Technical Admin | User provisioning, validated CSV imports/rollbacks, tamper-chain verification; blocked from clinical/MMU approval |

---

## Quick Start (Local Development)

### 1. Backend Setup & Reproducible Database Initialization
```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate  |  Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env   # Windows (or: cp .env.example .env)
```

To initialize a fresh local SQLite database (`karnataka_health.db`) from `data/datasets/` in evaluation mode, set a temporary evaluation password in `backend/.env` (`DEMO_MODE=true` and `DEMO_USER_PASSWORD=<your-local-password>`), or omit `DEMO_USER_PASSWORD` to let the seeder generate a random password printed once to your terminal:
```bash
python -m app.seed_data
python -m uvicorn app.main:app --reload --port 8008
```
Interactive OpenAPI docs: `http://127.0.0.1:8008/api/v1/docs`

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` in your browser and sign in with the email and password provisioned during database initialization. Next.js automatically proxies `/api/v1/*` requests to `http://127.0.0.1:8008` via `next.config.js`.

---

## Environment Variable Reference

| Variable | Component | Default / Purpose |
| :--- | :--- | :--- |
| `ENVIRONMENT` | Backend | `development`, `test`, or `production` |
| `DEMO_MODE` | Backend | `false` (enable only in non-production evaluation environments) |
| `DEMO_USER_PASSWORD` | Backend | Password used when auto-provisioning demo personas in local `DEMO_MODE` |
| `BOOTSTRAP_ADMIN_PASSWORD` | Backend | Used by `seed_data.py` to create initial `STATE_ADMIN` in non-demo mode |
| `SECRET_KEY` | Backend | Required (`>= 32` chars, non-placeholder) in `production`; auto-generated in local dev |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Backend | `60` |
| `DATABASE_URL` | Backend | `sqlite:///./karnataka_health.db` or PostgreSQL/PostGIS DSN |
| `ALLOWED_ORIGINS` | Backend | Comma-separated explicit origins (wildcard `*` blocked in production) |
| `DATASETS_DIR` | Backend | `../data/datasets` |
| `GROQ_API_KEY`, `WATSONX_API_KEY`, `WATSONX_PROJECT_ID` | Backend | Optional external LLM keys; falls back to `DETERMINISTIC_RULES_V2` when empty |
| `HMIS_*`, `POSHAN_*`, `IMD_*`, `DVDMS_*`, `GPS_108_*`, `ABDM_*` | Backend | Optional institutional API credentials (unconnected by default) |
| `NEXT_PUBLIC_API_URL` | Frontend | `/api/v1` |
| `BACKEND_INTERNAL_URL` | Frontend | `http://127.0.0.1:8008` |

---

## Testing, ETL & Controlled Demo CLI

- **Backend (Isolated Pytest Suite — does not mutate `karnataka_health.db`)**:
  ```bash
  cd backend
  python -m pytest -v
  ```
- **Frontend (TypeScript & Production Build)**:
  ```bash
  cd frontend
  npx tsc --noEmit
  npm run build
  ```
- **Reproducible ETL CLI (`Extract -> Validate -> Transform -> Load`)**:
  ```bash
  python etl/run_etl.py --dataset anganwadi_nutrition --file data/demo/demo_anganwadi_nutrition.csv --dry-run
  python etl/run_etl.py --dataset anganwadi_nutrition --file data/demo/demo_anganwadi_nutrition.csv
  ```
- **Controlled Demo Scenario Manager (Non-production evaluation only)**:
  ```bash
  python etl/manage_demo.py --action status
  python etl/manage_demo.py --action load
  python etl/manage_demo.py --action reset
  ```

---

## Detailed Documentation

- [System Architecture](docs/ARCHITECTURE.md)
- [Database & Seeding](docs/DATABASE.md)
- [10-Dimensional Vulnerability Index](docs/AI_MODEL.md)
- [Scoring Methodology & Thresholds](docs/SCORING_METHODOLOGY.md)
- [Reproducible ETL Pipeline](docs/ETL_PIPELINE.md)
- [Synthetic Demo Data Guide](docs/DEMO_DATA.md)
- [Data Sources & Provenance](docs/DATA_SOURCES.md)
- [Data Quality Report](docs/DATA_QUALITY_REPORT.md)
- [Geographic Anomaly & PHC Matching Report](docs/GEOGRAPHIC_ANOMALY_REPORT.md)
- [API Reference](docs/API_REFERENCE.md)
- [Security Controls](docs/SECURITY.md)
- [Testing Guide](docs/TESTING.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Known Limitations & Integration Status](docs/KNOWN_LIMITATIONS.md)
