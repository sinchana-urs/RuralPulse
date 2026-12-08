# Database Schema & Reproducible Setup

## Runtime Storage
- **Local Development / Evaluation**: SQLite (`backend/karnataka_health.db`, gitignored and excluded from source control due to its `>100 MB` footprint).
- **Production Schema Blueprint**: `backend/migrations/001_postgis_production_schema.sql` targets **PostgreSQL 16 + PostGIS 3.4** with `GEOGRAPHY(POINT, 4326)` generated columns and GIST spatial indexes.

## Core Tables (20 Active ORM Tables)
1. `users` & `revoked_tokens` — 7-role RBAC personas, jurisdiction codes (`district_code`, `taluk_code`, `facility_id`), failed-attempt tracking, revoked `jti` registry.
2. `lgd_villages` (`30,771` rows), `village_demographics` (`30,771`), `village_accessibility` (`30,771`)
3. `health_facilities` (`720`), `health_service_utilization` (`720`), `health_indicators` (`31`), `anganwadi_nutrition` (`480`), `weather_hazards` (`31`), `operational_resources` (`20`), `mmu_operations` (`10`), `data_availability_matrix` (`10`)
4. `vulnerability_scores` (`30,771`) — Composite `score`, `risk_level`, `predicted_score_7d`, all 10 dimension subscores, `scoring_version` (`2.0.0`), `data_completeness_pct`, and JSON factor attributions.
5. `ai_recommendations`, `mmu_missions`, `alerts`, `generated_reports`, `data_import_history`, `audit_logs`.

## Reproducible Initialization Commands
From `backend/`:
```bash
# 1. Create fresh database from data/datasets/
python -m app.seed_data

# 2. Re-align coordinates and recompute v2.0.0 scores without wiping users/missions
python -m scripts.recalculate_scores
```

Automatic migrations (`app.db_migrations.run_migrations()`) execute on FastAPI startup to apply additive columns, indexes, legacy status normalization, and SQLite append-only audit triggers (`trg_audit_no_update`, `trg_audit_no_delete`).
