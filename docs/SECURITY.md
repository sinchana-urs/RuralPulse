# Security Architecture & Controls

## Authentication & Session Governance
- **Password Hashing**: Salted `bcrypt` (`BCRYPT_WORK_FACTOR = 12`) in `backend/app/services/auth_service.py`. Weak/default passwords and non-bcrypt digests are rejected.
- **JWT Signing & Validation**: `HS256` tokens require `exp`, `sub`, `jti`, and `iss` (`ruralpulse-karnataka-auth`) claims. Logout persists `jti` into `revoked_tokens` for server-side token invalidation.
- **Secret Management**: Production (`ENVIRONMENT=production`) refuses startup if `SECRET_KEY` is missing, shorter than 32 chars, or matches a placeholder string. Non-production development writes an ephemeral 256-bit key into gitignored `.ruralpulse_local_secret`.
- **Brute-Force Protection**: 5 consecutive failed logins enforce a 300-second account cooldown (`HTTP 429`), alongside sliding-window per-IP throttling in `backend/app/routers/auth.py`.

## Authorization & Jurisdiction Isolation
- Enforced server-side via FastAPI dependencies in `backend/app/core/rbac.py` (`require_roles`, `resolve_jurisdiction_scope`, `verify_record_jurisdiction`).
- Scoped accounts (`DHO`, `THO`, `PHC_MO`, `MMU_COORDINATOR`) cannot bypass district/taluk boundaries via query parameters; violations return `HTTP 403` and log `CROSS_JURISDICTION_DENIED`.
- `SYS_ADMIN`, `PHC_MO`, and `MMU_COORDINATOR` cannot approve clinical recommendations or authorize MMU dispatches (`CLINICAL_APPROVAL_ROLES`, `MMU_DISPATCH_ROLES`).

## Audit Log Integrity
- `AuditLogger` (`backend/app/services/audit_service.py`) writes SHA-256 linked records (`prev_hash` -> `log_hash`) to `audit_logs` and mirrors JSON lines to gitignored `audit_archive.jsonl`.
- SQLite `BEFORE UPDATE` / `BEFORE DELETE` triggers prevent record alteration or deletion.
- `GET /api/v1/audit/verify` checks both `prev_hash` linkage and recomputed v2 payload SHA-256 hashes.

## Known Residual Hardening Items for Production
- Migrate frontend token persistence from `localStorage` (`AuthContext.tsx`) to `HttpOnly; Secure; SameSite=Lax` cookies behind HTTPS reverse proxy.
- Replace local JSONL archive with external immutable WORM/SIEM log forwarding and PostgreSQL `REVOKE UPDATE, DELETE ON audit_logs`.
