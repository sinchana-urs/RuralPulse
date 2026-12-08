import io
from pathlib import Path

from app.database import SessionLocal
from app.models.domain import AnganwadiNutrition, VulnerabilityScore

_DEMO_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "demo"


def test_end_to_end_etl_validation_scoring_api_report_and_idempotency(client, login_headers):
    sys_h = login_headers("SYS_ADMIN")
    state_h = login_headers("STATE_ADMIN")

    # 1 & 2. Validate conflicting CSV -> must reject invalid rows with exact diagnostics
    bad_bytes = (_DEMO_DIR / "99_demo_validation_conflicts.csv").read_bytes()
    res_bad = client.post(
        "/api/v1/data-sources/import",
        data={"dataset_key": "anganwadi_nutrition", "dry_run": "true"},
        files={"file": ("99_demo_validation_conflicts.csv", io.BytesIO(bad_bytes), "text/csv")},
        headers=sys_h,
    )
    assert res_bad.status_code == 400
    err_detail = res_bad.json()["detail"]
    assert err_detail["status"] == "REJECTED"
    assert err_detail["rejected_rows"] == 4
    codes = {e["error_code"] for e in err_detail["validation_errors"]}
    assert {"UNKNOWN_LGD_VILLAGE", "LOGICAL_INCONSISTENCY", "OUT_OF_RANGE", "DUPLICATE_PRIMARY_KEY", "TYPE_MISMATCH"} <= codes

    # 3. Validate clean demo nutrition CSV (dry-run), then import ALL scenario layers
    demo_ang_bytes = (_DEMO_DIR / "demo_anganwadi_nutrition.csv").read_bytes()
    res_dry = client.post(
        "/api/v1/data-sources/import",
        data={"dataset_key": "anganwadi_nutrition", "dry_run": "true"},
        files={"file": ("demo_anganwadi_nutrition.csv", io.BytesIO(demo_ang_bytes), "text/csv")},
        headers=sys_h,
    )
    assert res_dry.status_code == 200
    assert res_dry.json()["status"] == "VALIDATED"

    import_plan = [
        ("health_facilities", "demo_health_facilities.csv"),
        ("village_demographics", "demo_village_demographics.csv"),
        ("village_accessibility", "demo_village_accessibility.csv"),
        ("health_indicators", "demo_health_indicators.csv"),
        ("weather_hazards", "demo_weather_hazards.csv"),
        ("anganwadi_nutrition", "demo_anganwadi_nutrition.csv"),
    ]
    for ds_key, fname in import_plan:
        raw = (_DEMO_DIR / fname).read_bytes()
        r_imp = client.post(
            "/api/v1/data-sources/import",
            data={"dataset_key": ds_key, "dry_run": "false"},
            files={"file": (fname, io.BytesIO(raw), "text/csv")},
            headers=sys_h,
        )
        assert r_imp.status_code == 200, f"Import failed for {fname}: {r_imp.text}"
        assert r_imp.json()["status"] == "COMMITTED"
        if fname == "demo_health_facilities.csv":
            first_import_id = r_imp.json()["import_id"]

    # 4 & 5. DB persistence + scoring engine processed records (618842 Yelehundikaval in Mysuru 545)
    db = SessionLocal()
    try:
        awc_count_before = db.query(AnganwadiNutrition).filter(AnganwadiNutrition.anganwadi_id.like("AWC-DEMO-%")).count()
        assert awc_count_before == 4
        vs = db.query(VulnerabilityScore).filter(VulnerabilityScore.village_code == 618842).first()
        assert vs is not None
        assert vs.score >= 70.0
        assert vs.risk_level == "CRITICAL"
    finally:
        db.close()

    # 6 & 7. API endpoints return updated results & layer subscores for frontend consumption
    prof = client.get("/api/v1/geography/villages/618842", headers=state_h).json()
    assert prof["risk_level"] == "CRITICAL"
    assert prof["vulnerability_score"] >= 70.0

    vlist = client.get("/api/v1/geography/villages?district_code=545&risk_level=CRITICAL&limit=5", headers=state_h).json()
    assert any(v["village_code"] == 618842 and v["nutrition_subscore"] is not None for v in vlist)

    kpis_545 = client.get("/api/v1/vulnerability/kpis?district_code=545", headers=state_h).json()
    assert kpis_545["critical_villages"] >= 1

    # 8. Reports reflect exact same updated DB state
    rep_res = client.post(
        "/api/v1/reports/generate",
        json={"report_type": "HIGH_RISK_REGISTER", "district_code": 545, "format": "CSV"},
        headers=state_h,
    )
    assert rep_res.status_code == 200
    assert "618842" in rep_res.json()["content_text"]
    assert "CRITICAL" in rep_res.json()["content_text"]
    csv_dl = client.get(f"/api/v1/reports/{rep_res.json()['report_id']}/download", headers=state_h)
    assert csv_dl.status_code == 200
    assert b"618842" in csv_dl.content

    # 9. Re-running pipeline creates ZERO duplicates (UPSERT idempotency)
    r_rerun = client.post(
        "/api/v1/data-sources/import",
        data={"dataset_key": "anganwadi_nutrition", "dry_run": "false"},
        files={"file": ("demo_anganwadi_nutrition.csv", io.BytesIO(demo_ang_bytes), "text/csv")},
        headers=sys_h,
    )
    assert r_rerun.status_code == 200
    body = r_rerun.json()
    assert body["rows_inserted"] == 0
    assert body["rows_updated"] == 4

    db2 = SessionLocal()
    try:
        awc_count_after = db2.query(AnganwadiNutrition).filter(AnganwadiNutrition.anganwadi_id.like("AWC-DEMO-%")).count()
        assert awc_count_after == awc_count_before == 4
    finally:
        db2.close()

    # Clean up demo import via snapshot rollback so subsequent tests see clean baseline DB
    r_rb = client.post(f"/api/v1/data-sources/imports/{first_import_id}/rollback", headers=sys_h)
    assert r_rb.status_code == 200
