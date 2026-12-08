# Testing Guide

## Backend Automated Tests (`pytest`)
All backend tests run against an isolated temporary SQLite database provisioned by `backend/tests/conftest.py`. They never mutate `backend/karnataka_health.db` or `backend/audit_archive.jsonl`.

```bash
cd backend
python -m pytest -v
```

### Coverage Modules
- `tests/test_api.py`: `/health`, `/ready`, KPIs, district clusters, village subscores, MMU workflow + invalid state transition rejection, CSV dry-run validation, Poshan nutrition summary, integrations registry, and ReportLab PDF binary download.
- `tests/test_scoring.py`: 10-dimension weight summation (`1.0`), risk tier boundaries (`30/50/70`), conservative `50.0` missing-data baseline, and deterministic score reproducibility.
- `tests/test_security_rbac.py`: Unauthenticated access block (`401`), `bcrypt` enforcement & weak SHA-256 rejection, password strength policy, JWT `iss` validation, logout `jti` token revocation, 5-attempt login brute-force lockout (`429`), separation of duties (`SYS_ADMIN`/`MMU_COORDINATOR`), and `DHO`/`THO`/`PHC_MO` jurisdiction isolation.
- `tests/test_database_and_import_rollback.py`: Committed CSV import + SQLite snapshot rollback (`POST /imports/{id}/rollback`), SQLite `audit_logs` immutability triggers & SHA-256 payload tamper detection, and fresh database seeding (`seed_database()`).

## Frontend Verification
```bash
cd frontend
npx tsc --noEmit
npm run build
```
*Note: `npm run lint` requires `eslint` and `eslint-config-next` to be installed in `devDependencies` (not currently bundled inside `frontend/package.json`).*
