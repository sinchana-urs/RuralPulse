import io
import sqlite3
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.domain import AuditLog, LGDVillage, MMUMission, User, VulnerabilityScore
from app.seed_data import seed_database
from app.services.audit_service import AuditLogger


def test_csv_commit_and_snapshot_rollback(client, login_headers):
    sys_h = login_headers("SYS_ADMIN")

    csv_payload = (
        b"anganwadi_id,anganwadi_name,village_code,district_code,taluk_code,children_screened,sam_cases,mam_cases\n"
        b"AWC-COMMIT-TEST-1,Rollback Test AWC,598623,524,5446,45,2,3\n"
    )
    res_import = client.post(
        "/api/v1/data-sources/import",
        data={"dataset_key": "anganwadi_nutrition", "dry_run": "false"},
        files={"file": ("commit_test.csv", io.BytesIO(csv_payload), "text/csv")},
        headers=sys_h,
    )
    assert res_import.status_code == 200, res_import.text
    import_id = res_import.json()["import_id"]
    assert res_import.json()["status"] == "COMMITTED"

    res_rollback = client.post(f"/api/v1/data-sources/imports/{import_id}/rollback", headers=sys_h)
    assert res_rollback.status_code == 200, res_rollback.text
    assert res_rollback.json()["status"] == "ROLLED_BACK"

    # Audit ledger remains valid after database snapshot restoration
    verify_res = client.get("/api/v1/audit/verify", headers=sys_h)
    assert verify_res.status_code == 200
    assert verify_res.json()["chain_valid"] is True


def test_audit_immutability_trigger_and_payload_tamper_detection(tmp_path):
    db_file = tmp_path / "audit_tamper_test.db"
    eng = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    TestSession = sessionmaker(bind=eng)

    with eng.begin() as conn:
        conn.execute(text("""
            CREATE TRIGGER IF NOT EXISTS trg_audit_no_delete
            BEFORE DELETE ON audit_logs
            BEGIN
                SELECT RAISE(ABORT, 'Audit records cannot be deleted.');
            END;
        """))

    db = TestSession()
    try:
        AuditLogger.log_action(db=db, user_id="a@test", user_role="SYS_ADMIN", action="TEST_1", resource="RES", target_record="T1")
        AuditLogger.log_action(db=db, user_id="b@test", user_role="DHO", action="TEST_2", resource="RES", target_record="T2")
        assert AuditLogger.verify_chain(db)["chain_valid"] is True

        # Trigger blocks direct SQL delete
        try:
            db.execute(text("DELETE FROM audit_logs WHERE id = 1"))
            db.commit()
            assert False, "Expected trigger to reject DELETE on audit_logs"
        except Exception:
            db.rollback()
    finally:
        db.close()
        eng.dispose()

    # Simulate out-of-band raw SQLite payload modification (without trigger) to prove verify_chain detects tampering
    conn = sqlite3.connect(db_file)
    conn.execute("UPDATE audit_logs SET outcome = 'TAMPERED' WHERE id = 2")
    conn.commit()
    conn.close()

    eng2 = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    db2 = sessionmaker(bind=eng2)()
    try:
        ver = AuditLogger.verify_chain(db2)
        assert ver["chain_valid"] is False
        assert len(ver["payload_breaks"]) == 1
        assert ver["payload_breaks"][0]["log_id"] == 2
    finally:
        db2.close()
        eng2.dispose()


def test_fresh_database_seed_reproducibility(tmp_path, monkeypatch):
    """Verifies seed_database() builds a fresh 7-role, v2.0.0-scored DB cleanly from CSVs."""
    from app import config, database, db_migrations, seed_data

    datasets_dir = tmp_path / "datasets"
    datasets_dir.mkdir()
    (datasets_dir / "01_lgd_karnataka_administrative_master.csv").write_text(
        "village_code,village_name,state_code,state_name,district_code,district_name,taluk_code,taluk_name,latitude,longitude\n"
        "598623,Hanamaneri Inam,29,Karnataka,524,Bagalkote,5446,Badami,16.05,75.65\n"
        "598625,Karadigudd S.A.,29,Karnataka,524,Bagalkote,5446,Badami,16.08,75.68\n",
        encoding="utf-8",
    )
    (datasets_dir / "03_karnataka_health_facility_master.csv").write_text(
        "facility_id,facility_name,facility_type,district_code,taluk_code,village_code,beds,doctors_sanctioned,doctors_in_position,nurses_sanctioned,nurses_in_position\n"
        "KA-PHC-10011,PHC Badami Sector 1,PHC,524,5446,598623,6,2,1,3,2\n",
        encoding="utf-8",
    )

    fresh_db = tmp_path / "fresh_seed.db"
    fresh_eng = create_engine(f"sqlite:///{fresh_db.as_posix()}", connect_args={"check_same_thread": False})
    fresh_session = sessionmaker(autocommit=False, autoflush=False, bind=fresh_eng)

    monkeypatch.setattr(config.settings, "DATASETS_DIR", str(datasets_dir))
    monkeypatch.setattr(config.settings, "DEMO_MODE", True)
    monkeypatch.setattr(config.settings, "ENVIRONMENT", "development")
    monkeypatch.setattr(config.settings, "DEMO_USER_PASSWORD", "TempEvalPass#99")
    monkeypatch.setattr(database, "engine", fresh_eng)
    monkeypatch.setattr(database, "SessionLocal", fresh_session)
    monkeypatch.setattr(db_migrations, "engine", fresh_eng)
    monkeypatch.setattr(db_migrations, "SessionLocal", fresh_session)
    monkeypatch.setattr(seed_data, "engine", fresh_eng)
    monkeypatch.setattr(seed_data, "SessionLocal", fresh_session)

    seed_database()

    db = fresh_session()
    try:
        assert db.query(LGDVillage).count() == 2
        assert db.query(VulnerabilityScore).count() == 2
        distinct_roles = {u.role for u in db.query(User).all()}
        assert len(distinct_roles) == 7
        assert db.query(MMUMission).filter(MMUMission.status == "ASSIGNED").count() == 2
        assert db.query(AuditLog).count() >= 1
    finally:
        db.close()
        fresh_eng.dispose()
