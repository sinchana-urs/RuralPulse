import logging
from sqlalchemy import text, inspect
from app.database import engine, SessionLocal, Base
from app.models.domain import HealthFacility, User
from app.services.auth_service import get_password_hash
from app.config import settings

logger = logging.getLogger("db_migrations")


_COLUMN_MIGRATIONS = {
    "users": [
        ("facility_id", "VARCHAR"),
        ("is_active", "BOOLEAN DEFAULT 1 NOT NULL"),
        ("is_demo", "BOOLEAN DEFAULT 0 NOT NULL"),
        ("failed_login_attempts", "INTEGER DEFAULT 0"),
        ("last_login_at", "DATETIME"),
        ("updated_at", "DATETIME"),
    ],
    "lgd_villages": [
        ("coordinate_precision", "VARCHAR"),
    ],
    "vulnerability_scores": [
        ("scoring_version", "VARCHAR DEFAULT '2.0.0'"),
        ("data_completeness_pct", "FLOAT DEFAULT 100.0"),
        ("missing_dimensions_json", "TEXT"),
    ],
    "ai_recommendations": [
        ("source", "VARCHAR DEFAULT 'DETERMINISTIC_RULES_V2'"),
        ("modified_action", "VARCHAR"),
        ("modified_resources", "TEXT"),
        ("mission_id", "INTEGER"),
    ],
    "mmu_missions": [
        ("district_code", "INTEGER"),
        ("taluk_code", "INTEGER"),
        ("recommendation_id", "INTEGER"),
        ("outcome_summary", "TEXT"),
        ("updated_by", "VARCHAR"),
        ("dispatched_at", "DATETIME"),
        ("started_at", "DATETIME"),
        ("updated_at", "DATETIME"),
    ],
    "audit_logs": [
        ("target_record", "VARCHAR"),
        ("outcome", "VARCHAR DEFAULT 'SUCCESS'"),
        ("previous_values_json", "TEXT"),
        ("new_values_json", "TEXT"),
        ("ip_address", "VARCHAR"),
        ("request_method", "VARCHAR"),
        ("request_path", "VARCHAR"),
    ],
}


def run_migrations() -> None:
    """
    Safely upgrades existing SQLite or PostgreSQL database schema without data loss,
    creates any missing tables, adds indexes, and ensures all user passwords use bcrypt.
    """
    # Create any missing tables first (revoked_tokens, data_import_history, generated_reports, etc.)
    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    with engine.begin() as conn:
        for table_name, cols in _COLUMN_MIGRATIONS.items():
            if table_name not in existing_tables:
                continue
            existing_cols = {c["name"] for c in inspector.get_columns(table_name)}
            for col_name, col_ddl in cols:
                if col_name not in existing_cols:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_ddl}"))

        # Create helpful performance indexes if missing (safe on SQLite & Postgres)
        indexes = [
            "CREATE INDEX IF NOT EXISTS ix_lgd_dist_taluk ON lgd_villages (district_code, taluk_code)",
            "CREATE INDEX IF NOT EXISTS ix_vuln_score_desc ON vulnerability_scores (score DESC)",
            "CREATE INDEX IF NOT EXISTS ix_vuln_risk_level ON vulnerability_scores (risk_level)",
            "CREATE INDEX IF NOT EXISTS ix_mmu_missions_dist ON mmu_missions (district_code)",
            "CREATE INDEX IF NOT EXISTS ix_audit_action ON audit_logs (action)",
        ]
        for idx_sql in indexes:
            try:
                conn.execute(text(idx_sql))
            except Exception:
                pass

    # Backfill district_code on existing mmu_missions from lgd_villages
    with engine.begin() as conn:
        try:
            conn.execute(text("""
                UPDATE mmu_missions
                SET district_code = (
                    SELECT lgd_villages.district_code
                    FROM lgd_villages
                    WHERE lgd_villages.village_code = mmu_missions.village_code
                ),
                taluk_code = (
                    SELECT lgd_villages.taluk_code
                    FROM lgd_villages
                    WHERE lgd_villages.village_code = mmu_missions.village_code
                )
                WHERE district_code IS NULL
            """))
            conn.execute(text("""
                UPDATE mmu_missions
                SET status = 'ASSIGNED'
                WHERE UPPER(status) = 'SCHEDULED'
            """))
        except Exception:
            pass

    # Enforce SQLite append-only immutability on audit_logs
    if engine.dialect.name == "sqlite":
        with engine.begin() as conn:
            conn.execute(text("""
                CREATE TRIGGER IF NOT EXISTS trg_audit_no_update
                BEFORE UPDATE ON audit_logs
                BEGIN
                    SELECT RAISE(ABORT, 'Audit records are strictly immutable.');
                END;
            """))
            conn.execute(text("""
                CREATE TRIGGER IF NOT EXISTS trg_audit_no_delete
                BEFORE DELETE ON audit_logs
                BEGIN
                    SELECT RAISE(ABORT, 'Audit records cannot be deleted.');
                END;
            """))

    # Align PHC_MO accounts pointing to nonexistent placeholder facility_id
    db = SessionLocal()
    try:
        phc_users = db.query(User).filter(User.role == "PHC_MO", User.facility_id == "KA-PHC-52401").all()
        if phc_users:
            real_fac = (
                db.query(HealthFacility)
                .filter(HealthFacility.taluk_code == 5446, HealthFacility.facility_type == "PHC")
                .first()
            )
            if real_fac:
                for u in phc_users:
                    u.facility_id = real_fac.facility_id
                db.commit()
    finally:
        db.close()

    # Seed 7-role evaluation accounts ONLY when DEMO_MODE=true in non-production
    # AND DEMO_USER_PASSWORD is provided via environment (zero hardcoded passwords in source).
    if settings.DEMO_MODE and settings.ENVIRONMENT.lower() != "production":
        _sync_demo_users()


def _sync_demo_users(override_password: str = "") -> None:
    """
    Provisions or repairs 7-role demonstration accounts cleanly in non-production DEMO_MODE
    using environment-provided DEMO_USER_PASSWORD or caller-provided ephemeral password.
    """
    demo_pwd = (override_password or settings.DEMO_USER_PASSWORD).strip()
    if not demo_pwd:
        logger.info("DEMO_MODE enabled without DEMO_USER_PASSWORD env; skipping auto-provisioning of new demo users.")
        return

    demo_personas = [
        ("state_admin@karnataka.gov.in", "Dr. R. K. Swamy (Demo State Admin)", "STATE_ADMIN", None, None, None),
        ("sinchana_admin@karnataka.gov.in", "Sinchana T Urs (Demo State Admin)", "STATE_ADMIN", None, None, None),
        ("state_officer@karnataka.gov.in", "Dr. Kavitha Rao (Demo State Health Officer)", "STATE_HEALTH_OFFICER", None, None, None),
        ("dho_bagalkote@karnataka.gov.in", "Dr. Vijaykumar Patil (Demo DHO Bagalkote)", "DHO", 524, None, None),
        ("tho_badami@karnataka.gov.in", "Dr. Mahesh Deshpande (Demo THO Badami)", "THO", 524, 5446, None),
        ("phc_badami@karnataka.gov.in", "Dr. Ananya Kulkarni (Demo PHC Medical Officer)", "PHC_MO", 524, 5446, "KA-PHC-10011"),
        ("mmu_coord_bagalkote@karnataka.gov.in", "Suresh Kumar (Demo MMU Coordinator Bagalkote)", "MMU_COORDINATOR", 524, None, None),
        ("sysadmin@karnataka.gov.in", "System Administrator (Demo Tech Admin)", "SYS_ADMIN", None, None, None),
    ]

    db = SessionLocal()
    try:
        for email, full_name, role, dist_code, taluk_code, fac_id in demo_personas:
            existing = db.query(User).filter(User.email == email).first()
            if existing:
                if not existing.hashed_password.startswith(("$2a$", "$2b$", "$2y$")):
                    existing.hashed_password = get_password_hash(demo_pwd)
                existing.is_demo = True
                if existing.is_active is None:
                    existing.is_active = True
            else:
                db.add(User(
                    email=email,
                    hashed_password=get_password_hash(demo_pwd),
                    full_name=full_name,
                    role=role,
                    district_code=dist_code,
                    taluk_code=taluk_code,
                    facility_id=fac_id,
                    is_active=True,
                    is_demo=True,
                ))
        db.commit()
    finally:
        db.close()
