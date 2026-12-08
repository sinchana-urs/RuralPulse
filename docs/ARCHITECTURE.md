# System Architecture

## Runtime Components

```text
[ Browser: Next.js 14 App Router + React 18 + Leaflet ]
                         │
                         │  REST / JSON over /api/v1/*
                         │  (Next.js rewrite -> BACKEND_INTERNAL_URL)
                         ▼
[ Backend API: FastAPI v2.0.0 (Port 8008) ]
   ├── Auth Router (/auth)           — bcrypt, JWT + issuer validation, JTI revocation, 5-attempt lockout
   ├── Geography & Facilities        — 31 Districts, 240 Taluks, 30,771 LGD villages, 720 facilities
   ├── Vulnerability & Alerts        — Precomputed 10-D scores, GeoJSON, alert lifecycle & Open-Meteo proxy
   ├── Recommendations & MMUs        — Human-in-the-loop officer approvals & field dispatch state machine
   ├── Data Governance & Reports     — Validated CSV dry-run/commit, snapshot rollback, ReportLab PDF/CSV
   └── Audit Ledger                  — SHA-256 hash chain + SQLite append-only triggers + JSONL mirror
                         │
                         ▼
[ Persistence: SQLite (local development) / PostgreSQL 16 + PostGIS 3.4 (target schema) ]
```

## Provenance Tiers
- **Baseline Official Tables**: LGD 2026 administrative codes (`30,771` villages), Census/DCHB demographics, facility registry (`720` records), district indicators (`31` districts), Anganwadi nutrition (`480` records).
- **Derived Geospatial Coordinates**: `30,373` of `30,771` village coordinates use deterministic district-bounded centroid estimates (`DISTRICT_BOUNDED_CENTROID_ESTIMATE`) where upstream coordinates were out of bounds; `398` retain `LGD_MASTER_SOURCE`.
- **Protected / Unconnected Systems**: Live HMIS, Poshan Tracker API, DVDMS stock feeds, 108 GPS telemetry, ABDM, official IMD, IBM watsonx.ai, and Groq LLM require departmental MoUs or external API keys and remain unconnected unless configured in environment variables.
