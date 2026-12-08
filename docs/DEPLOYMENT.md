# Deployment Architecture & Instructions

## Local / VM Containerized Deployment (Docker Compose)
Root `docker-compose.yml` orchestrates `backend` (`port 8008`) and `frontend` (`port 3000`):

1. Configure `backend/.env` from `backend/.env.example`:
   - Set `ENVIRONMENT=production`
   - Set `DEMO_MODE=false`
   - Set a random 32+ character `SECRET_KEY`
   - Set `ALLOWED_ORIGINS=https://your-domain.example` (never `*`)
2. Build and start containers:
   ```bash
   docker compose up --build -d
   ```
3. Initialize the database on first boot inside the backend container:
   ```bash
   docker compose exec backend python -m app.seed_data
   ```

## Managed Cloud Deployment (Render Blueprint + Managed PostgreSQL)
Root `render.yaml` defines two web services (`ruralpulse-backend` and `ruralpulse-frontend`).
- For persistent cloud deployments, attach a managed **PostgreSQL 16 + PostGIS 3.4** database (`DATABASE_URL=postgresql+psycopg2://...`), run `backend/migrations/001_postgis_production_schema.sql`, and seed with `BOOTSTRAP_ADMIN_PASSWORD` configured. Avoid ephemeral local SQLite disks in production PaaS containers because container restarts erase unpersisted `.db` and JSONL files.
