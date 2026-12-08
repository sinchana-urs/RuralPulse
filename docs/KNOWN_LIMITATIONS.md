# Known Limitations & Unconnected External Integrations

RuralPulse maintains strict technical honesty regarding prototype vs. production capabilities:

## External Integrations Status
- **Connected (Public Proxy Only)**: `weather_sync.py` queries the public Open-Meteo API for district-centroid weather updates (`PUBLIC_PROXY_ACTIVE_OFFICIAL_IMD_PENDING`).
- **Unconnected / Integration-Ready Only** (`INTEGRATION_READY_NOT_CONNECTED`):
  - **Karnataka HMIS** (MoHFW / NHM Karnataka)
  - **Poshan Tracker** (WCD Karnataka)
  - **Official IMD / KSNDMC API**
  - **DVDMS Drug Logistics Stock Feeds**
  - **108 MMU Real-Time GPS Telemetry**
  - **ABDM / HFR Facility APIs**
  - **IBM watsonx.ai & Groq LLM** (optional API keys; `DETERMINISTIC_RULES_V2` handles offline recommendations deterministically).

## Spatial, Scoring & Production Gaps
1. **Village Coordinate Precision**: `30,373` of `30,771` villages (`98.7%`) use deterministic district-bounded centroid estimates (`DISTRICT_BOUNDED_CENTROID_ESTIMATE`) pending official Survey of India / KGIS BHUVAN cadastral village polygons.
2. **PostgreSQL / PostGIS Verification**: `backend/migrations/001_postgis_production_schema.sql` exists for PostgreSQL 16 + PostGIS 3.4, and `psycopg2-binary` is listed in `requirements.txt`, but local verification runs exclusively on SQLite (`psycopg2` not installed locally).
3. **Token Persistence in Browser**: `AuthContext.tsx` stores JWT tokens in `localStorage`; migration to `HttpOnly; Secure; SameSite=Lax` cookies behind HTTPS is recommended before statewide rollout.
4. **Automated Frontend Tests & ESLint**: TypeScript type-checking and Next.js production builds pass, but Jest/Playwright UI tests and `eslint-config-next` devDependencies are not yet configured.
