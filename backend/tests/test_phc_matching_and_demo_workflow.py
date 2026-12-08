import hashlib
from pathlib import Path
from unittest.mock import patch

import pytest

from app import config
from app.database import SessionLocal
from app.etl.contracts import DATASET_CONTRACTS
from app.etl.extractor import extract_csv_bytes
from app.etl.validator import validate_dataset
from app.models.domain import AuditLog, HealthFacility, MMUMission, User, VulnerabilityScore
from app.services.demo_workflow import load_demo_scenarios, reset_demo_scenarios
from app.services.phc_matcher import PHCMatchIndex

_DEMO_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "demo"
_DATASETS_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "datasets"


def _snapshot_all_scores(db):
    cols = [col.name for col in VulnerabilityScore.__table__.columns]
    rows = db.query(VulnerabilityScore).order_by(VulnerabilityScore.village_code).all()
    return {
        row.village_code: tuple(getattr(row, c) for c in cols)
        for row in rows
    }


def _hash_canonical_csvs():
    return {
        fp.name: hashlib.sha256(fp.read_bytes()).hexdigest()
        for fp in sorted(_DATASETS_DIR.glob("*.csv"))
    }


def test_all_six_dataset_contracts_and_missing_sentinel_preservation():
    assert set(DATASET_CONTRACTS.keys()) == {
        "anganwadi_nutrition",
        "health_facilities",
        "weather_hazards",
        "village_demographics",
        "village_accessibility",
        "health_indicators",
    }

    # Missing infrastructure columns in demo_village_demographics.csv (938736) must be preserved as None, NOT zero
    ext = extract_csv_bytes((_DEMO_DIR / "demo_village_demographics.csv").read_bytes(), "demo_village_demographics.csv")
    rep = validate_dataset(ext, "village_demographics", valid_village_codes={598623, 617547, 939730, 618842, 619602})
    assert rep.schema_valid is True
    assert rep.rejected_rows_count == 0
    rec_missing = [r for r in rep.valid_records if r["village_code"] == 619602][0]
    assert rec_missing["road_access"] is None
    assert "road_access" in rec_missing["_missing_fields"]


def test_phc_deterministic_matching_strategy_prevents_random_or_cross_district_joins():
    facs = [
        HealthFacility(facility_id="KA-PHC-10011", facility_name="PHC Badami Sector 1", facility_type="PHC", district_code=524, taluk_code=5446),
        HealthFacility(facility_id="KA-PHC-10002", facility_name="PHC Jamkhandi Sector 1", facility_type="PHC", district_code=524, taluk_code=5444),
        HealthFacility(facility_id="KA-PHC-10999", facility_name="PHC Other District", facility_type="PHC", district_code=534, taluk_code=5562),
    ]
    idx = PHCMatchIndex(facs)

    # 1. Exact taluk match -> HIGH confidence
    m1 = idx.resolve("KA-PHC-10011", village_district_code=524, village_taluk_code=5446)
    assert m1.method == "DIRECT_VERIFIED_TALUK_MATCH"
    assert m1.confidence == "HIGH"

    # 2. Cross-taluk same-district match -> MEDIUM_LOW confidence
    m2 = idx.resolve("KA-PHC-10002", village_district_code=524, village_taluk_code=5446)
    assert m2.method == "SAME_DISTRICT_CROSS_TALUK_MATCH"
    assert m2.confidence == "MEDIUM_LOW"

    # 3. Missing OR wrong-district modulo collision -> deterministic taluk primary PHC (never random or wrong district)
    m3 = idx.resolve("KA-PHC-10999", village_district_code=524, village_taluk_code=5446)
    assert m3.method == "TALUK_PRIMARY_PHC_DETERMINISTIC"
    assert m3.confidence == "MODERATE_TALUK_MATCH"
    assert m3.facility.facility_id == "KA-PHC-10011"

    m4 = idx.resolve("KA-PHC-10000", village_district_code=524, village_taluk_code=5446)
    assert m4.method == "TALUK_PRIMARY_PHC_DETERMINISTIC"
    assert m4.facility.facility_id == "KA-PHC-10011"

    # 4. Completely empty district -> UNMATCHED (never fabricates facility)
    m5 = idx.resolve("KA-PHC-10000", village_district_code=999, village_taluk_code=9999)
    assert m5.method == "UNMATCHED"
    assert m5.facility is None


def test_controlled_demo_workflow_load_explainability_and_safe_reset(client, login_headers, monkeypatch):
    # Ensure DEMO_MODE=false blocks demo endpoints cleanly
    monkeypatch.setattr(config.settings, "DEMO_MODE", False)
    sys_h = login_headers("SYS_ADMIN")
    state_h = login_headers("STATE_ADMIN")
    assert client.post("/api/v1/data-sources/demo/load", headers=sys_h).status_code == 403

    # Enable non-production DEMO_MODE and verify full controlled lifecycle
    monkeypatch.setattr(config.settings, "DEMO_MODE", True)
    monkeypatch.setattr(config.settings, "ENVIRONMENT", "test")

    db = SessionLocal()
    try:
        users_before = db.query(User).count()
        baseline_score_618842 = db.query(VulnerabilityScore).filter(VulnerabilityScore.village_code == 618842).first().score
    finally:
        db.close()

    load_res = client.post("/api/v1/data-sources/demo/load", headers=sys_h)
    assert load_res.status_code == 200, load_res.text
    load_data = load_res.json()
    assert load_data["demo_active"] is True

    by_code = {row["village_code"]: row for row in load_data["scenario_villages"]}
    assert by_code[939730]["risk_level"] == "LOW"
    assert by_code[617547]["risk_level"] == "MEDIUM"
    assert by_code[598623]["risk_level"] == "HIGH"
    assert by_code[618842]["risk_level"] == "CRITICAL"
    assert by_code[619602]["data_completeness_pct"] < 100.0

    # Verify full 10-D scoring explainability & SYNTHETIC_DEMO_RECORD provenance via API
    prof = client.get("/api/v1/geography/villages/618842", headers=state_h).json()
    assert prof["provenance_classification"] == "SYNTHETIC_DEMO_RECORD"
    assert prof["risk_level"] == "CRITICAL"
    assert len(prof["all_dimensions"]) == 10
    assert sum(d["weight_pct"] for d in prof["all_dimensions"]) == 100
    assert "CRITICAL threshold" in prof["classification_reason"]
    assert prof["phc_match_method"] is not None

    # Verify safe reset restores exact baseline without deleting users
    reset_res = client.post("/api/v1/data-sources/demo/reset", headers=sys_h)
    assert reset_res.status_code == 200, reset_res.text
    assert reset_res.json()["demo_active"] is False

    db2 = SessionLocal()
    try:
        assert db2.query(User).count() == users_before
        restored_618842 = db2.query(VulnerabilityScore).filter(VulnerabilityScore.village_code == 618842).first()
        assert restored_618842.score == baseline_score_618842
    finally:
        db2.close()


def test_etl_transaction_rollback_preserves_db_on_mid_load_failure():
    db = SessionLocal()
    try:
        before_count = db.query(HealthFacility).filter(HealthFacility.facility_id == "DEMO-FAC-545-01").count()
        with patch("app.etl.loader.DataImportHistory", side_effect=RuntimeError("Simulated mid-transaction failure")):
            from app.etl.runner import run_csv_etl

            try:
                run_csv_etl(
                    db=db,
                    dataset_key="health_facilities",
                    filename="demo_health_facilities.csv",
                    csv_bytes=(_DEMO_DIR / "demo_health_facilities.csv").read_bytes(),
                    uploaded_by="rollback_probe",
                    user_role="SYS_ADMIN",
                    dry_run=False,
                    rescore=False,
                )
            except RuntimeError:
                pass
        after_count = db.query(HealthFacility).filter(HealthFacility.facility_id == "DEMO-FAC-545-01").count()
        assert after_count == before_count
    finally:
        db.close()


def test_demo_reset_restores_all_affected_scores_and_metadata_exact(monkeypatch):
    """
    Regression test for the 3,964 non-demo district village score drift bug.
    Verifies exact restoration across all 20 VulnerabilityScore columns (including
    completeness and calculated_at), reset idempotency, and preservation of
    users, MMU missions, audit logs, and canonical CSV datasets.
    """
    monkeypatch.setattr(config.settings, "DEMO_MODE", True)
    monkeypatch.setattr(config.settings, "ENVIRONMENT", "test")
    monkeypatch.setattr(config.settings, "DATASETS_DIR", str(_DATASETS_DIR))

    csv_hashes_before = _hash_canonical_csvs()
    db = SessionLocal()
    try:
        scores_before = _snapshot_all_scores(db)
        users_before = [(u.id, u.email, u.role, u.hashed_password) for u in db.query(User).order_by(User.id).all()]
        missions_before = db.query(MMUMission).count()
        audit_before_ids = {a.id for a in db.query(AuditLog.id).all()}

        # Verify regression target villages exist in baseline
        assert 598402 in scores_before
        assert 598410 in scores_before

        load_res = load_demo_scenarios(db, _DEMO_DIR, actor="regression_tester")
        assert load_res["demo_active"] is True
        assert load_res["demo_facilities_loaded"] == 2
        assert load_res["demo_anganwadi_loaded"] == 4

        # Second load while already loaded keeps original baseline snapshot intact
        load_res_2 = load_demo_scenarios(db, _DEMO_DIR, actor="regression_tester")
        assert load_res_2["demo_active"] is True

        scores_during = _snapshot_all_scores(db)
        assert scores_during[618842] != scores_before[618842]

        reset_res = reset_demo_scenarios(db, _DEMO_DIR, actor="regression_tester")
        assert reset_res["demo_active"] is False
        assert reset_res["restore_snapshot_present"] is False
        assert reset_res["rescored_villages"] == 0

        scores_after_reset = _snapshot_all_scores(db)
        diffs = [vc for vc in scores_before if scores_after_reset.get(vc) != scores_before[vc]]
        assert diffs == [], f"{len(diffs)} villages differed after reset, e.g. {diffs[:5]}"
        assert set(scores_after_reset.keys()) == set(scores_before.keys())

        # Second reset must be a strict idempotent no-op
        reset_res_2 = reset_demo_scenarios(db, _DEMO_DIR, actor="regression_tester")
        assert reset_res_2["demo_active"] is False
        assert reset_res_2["restored_baseline_rows"] == 0
        assert reset_res_2["restored_score_rows"] == 0
        assert reset_res_2["rescored_villages"] == 0
        assert _snapshot_all_scores(db) == scores_before

        # Preserve users, MMU missions, prior audit records, and canonical CSVs
        users_after = [(u.id, u.email, u.role, u.hashed_password) for u in db.query(User).order_by(User.id).all()]
        assert users_after == users_before
        assert db.query(MMUMission).count() == missions_before
        audit_after_ids = {a.id for a in db.query(AuditLog.id).all()}
        assert audit_before_ids.issubset(audit_after_ids)
        assert _hash_canonical_csvs() == csv_hashes_before
    finally:
        db.close()


def test_demo_reset_rollback_and_recovery_on_failure(monkeypatch):
    monkeypatch.setattr(config.settings, "DEMO_MODE", True)
    monkeypatch.setattr(config.settings, "ENVIRONMENT", "test")

    db = SessionLocal()
    try:
        scores_before = _snapshot_all_scores(db)
        load_demo_scenarios(db, _DEMO_DIR, actor="rollback_tester")

        # Inject a failure partway through restoration after DEMO-FAC/AWC deletes are staged
        with patch("app.services.demo_workflow._restore_vulnerability_scores", side_effect=RuntimeError("Injected restore failure")):
            with pytest.raises(RuntimeError, match="Injected restore failure"):
                reset_demo_scenarios(db, _DEMO_DIR, actor="rollback_tester")

        # Transaction rollback must keep demo facilities/AWCs intact and snapshot file preserved
        assert db.query(HealthFacility).filter(HealthFacility.facility_id.like("DEMO-FAC-%")).count() == 2
        restore_file = Path(config.settings.DB_BACKUP_DIR) / "demo_baseline_restore.json"
        assert restore_file.exists()

        # Retry without failure recovers cleanly to exact baseline
        recovery_res = reset_demo_scenarios(db, _DEMO_DIR, actor="rollback_tester")
        assert recovery_res["demo_active"] is False
        assert _snapshot_all_scores(db) == scores_before
    finally:
        db.close()


def test_demo_load_partial_failure_recovers_via_reset(monkeypatch):
    monkeypatch.setattr(config.settings, "DEMO_MODE", True)
    monkeypatch.setattr(config.settings, "ENVIRONMENT", "test")

    db = SessionLocal()
    try:
        scores_before = _snapshot_all_scores(db)

        real_run_etl = __import__("app.services.demo_workflow", fromlist=["run_csv_etl"]).run_csv_etl
        call_count = {"n": 0}

        def partial_fail_etl(*args, **kwargs):
            call_count["n"] += 1
            if call_count["n"] >= 3:
                return False, {"status": "REJECTED", "message": "Injected mid-load failure"}
            return real_run_etl(*args, **kwargs)

        with patch("app.services.demo_workflow.run_csv_etl", side_effect=partial_fail_etl):
            with pytest.raises(RuntimeError, match="Demo load failed"):
                load_demo_scenarios(db, _DEMO_DIR, actor="partial_load_tester")

        # Snapshot exists and reset cleanly restores exact baseline
        reset_res = reset_demo_scenarios(db, _DEMO_DIR, actor="partial_load_tester")
        assert reset_res["demo_active"] is False
        assert _snapshot_all_scores(db) == scores_before
    finally:
        db.close()
