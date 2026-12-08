# API Reference (v2.0.0)

Base prefix: `/api/v1` (Interactive OpenAPI Docs at `http://127.0.0.1:8008/api/v1/docs`).
All endpoints except `/auth/login`, `/health`, `/ready`, and `/` require a valid `Authorization: Bearer <JWT>` header.

| Router | Endpoints | Role Restrictions |
| :--- | :--- | :--- |
| **Health** | `GET /health`, `GET /ready` | Public |
| **Auth** (`auth.py`) | `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`, `POST /auth/change-password`, `POST /auth/register`, `GET /auth/users`, `PATCH /auth/users/{id}`, `POST /auth/users/{id}/reset-password`, `GET /auth/roles` | User provisioning/reset restricted to `STATE_ADMIN`, `SYS_ADMIN` |
| **Geography** (`geography.py`) | `GET /geography/districts`, `GET /geography/taluks`, `GET /geography/clusters`, `GET /geography/villages`, `GET /geography/villages/{village_code}` | All authenticated roles (jurisdiction-filtered) |
| **Facilities** (`facilities.py`) | `GET /facilities` | All authenticated roles (`PHC_MO` scoped to `facility_id` if present) |
| **Vulnerability** (`vulnerability.py`) | `GET /vulnerability/kpis`, `GET /vulnerability/geojson` | All authenticated roles (jurisdiction-filtered) |
| **Recommendations** (`recommendations.py`) | `GET /recommendations/engine-status`, `GET /recommendations`, `POST /recommendations/{id}/review` | Review restricted to `STATE_ADMIN`, `STATE_HEALTH_OFFICER`, `DHO`, `THO` |
| **MMUs** (`mmus.py`) | `GET /mmus`, `GET /mmus/missions`, `POST /mmus/dispatch`, `PATCH /mmus/missions/{id}/status` | Dispatch: `STATE_ADMIN`/`STATE_HEALTH_OFFICER`/`DHO`/`THO`; Status execution: `MMU_COORDINATOR`/`DHO`/`THO`/`STATE_HEALTH_OFFICER` |
| **Alerts** (`alerts.py`) | `GET /alerts`, `POST /alerts/{id}/action`, `POST /alerts/sync-live-weather` | Weather sync: clinical approval roles + `SYS_ADMIN` |
| **Nutrition** (`nutrition.py`) | `GET /nutrition/summary` | Operational & statewide roles (jurisdiction-filtered) |
| **Data Sources** (`data_sources.py`) | `GET /data-sources`, `GET /data-sources/specs`, `GET /data-sources/imports`, `POST /data-sources/import`, `POST /data-sources/imports/{id}/rollback`, `GET /data-sources/export/{key}` | Imports, history & rollback restricted to `SYS_ADMIN`, `STATE_ADMIN` |
| **Integrations** (`integrations.py`) | `GET /integrations/status` | All authenticated roles |
| **Audit** (`audit.py`) | `GET /audit/logs`, `GET /audit/verify` | `SYS_ADMIN`, `STATE_ADMIN` |
| **Reports** (`reports.py`) | `POST /reports/generate`, `GET /reports/{report_id}/download` | All authenticated roles (jurisdiction-verified) |
