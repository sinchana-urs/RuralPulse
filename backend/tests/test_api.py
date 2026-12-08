import io


def test_health_and_statewide_geography(client, login_headers):
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200
    h = login_headers("STATE_ADMIN")

    kpis = client.get("/api/v1/vulnerability/kpis", headers=h).json()
    assert kpis["total_villages"] == 30771
    assert kpis["total_districts"] == 31
    assert kpis["total_taluks"] == 240
    assert kpis["total_facilities"] == 720

    clusters = client.get("/api/v1/geography/clusters?level=district", headers=h).json()
    assert clusters["total_clusters"] == 31

    villages = client.get("/api/v1/geography/villages?district_code=524&limit=5", headers=h).json()
    assert len(villages) == 5
    assert "healthcare_access_subscore" in villages[0]
    assert "nutrition_subscore" in villages[0]
    assert "environmental_subscore" in villages[0]

    # Invalid village ID rejected
    assert client.get("/api/v1/geography/villages/999999999", headers=h).status_code == 404


def test_mmu_full_lifecycle_and_audit_chain(client, login_headers):
    dho_h = login_headers("DHO")
    mmu_h = login_headers("MMU_COORDINATOR")
    sys_h = login_headers("SYS_ADMIN")

    # 1. DHO assigns mission in Bagalkote village (598623)
    res_assign = client.post(
        "/api/v1/mmus/dispatch",
        json={
            "mmu_id": "KA-MMU-524-01",
            "village_code": 598623,
            "mission_name": "Pytest Verified Outreach Mission",
            "scheduled_date": "2026-12-05",
            "priority": "HIGH",
            "beneficiaries_targeted": 60,
        },
        headers=dho_h,
    )
    assert res_assign.status_code == 200
    mission_id = res_assign.json()["id"]
    assert res_assign.json()["status"] == "ASSIGNED"

    # 2. MMU Coordinator moves ASSIGNED -> DISPATCHED -> IN_PROGRESS -> COMPLETED
    for st, extra in [
        ("DISPATCHED", {}),
        ("IN_PROGRESS", {}),
        ("COMPLETED", {"beneficiaries_served": 58, "outcome_summary": "All high-risk mothers screened"}),
    ]:
        payload = {"status": st, **extra}
        r_upd = client.patch(f"/api/v1/mmus/missions/{mission_id}/status", json=payload, headers=mmu_h)
        assert r_upd.status_code == 200
        assert r_upd.json()["status"] == st

    # Verify invalid reverse transition is rejected
    bad_upd = client.patch(
        f"/api/v1/mmus/missions/{mission_id}/status",
        json={"status": "DISPATCHED"},
        headers=mmu_h,
    )
    assert bad_upd.status_code == 400

    # Verify completed status persists on query
    missions = client.get("/api/v1/mmus/missions?district_code=524", headers=mmu_h).json()
    matched = [m for m in missions if m["id"] == mission_id]
    assert len(matched) == 1
    assert matched[0]["status"] == "COMPLETED"
    assert matched[0]["beneficiaries_served"] == 58

    # Verify audit chain integrity
    verify_res = client.get("/api/v1/audit/verify", headers=sys_h).json()
    assert verify_res["chain_valid"] is True
    assert verify_res["payload_breaks"] == []


def test_validated_csv_import_and_rejects_corrupt_input(client, login_headers):
    h = login_headers("SYS_ADMIN")

    # 1. Invalid LGD village_code must be rejected atomically
    bad_csv = b"anganwadi_id,anganwadi_name,village_code,district_code,taluk_code,children_screened,sam_cases,mam_cases\nAWC-TEST-999,Bad Village AWC,999999999,524,5446,40,1,2\n"
    res_bad = client.post(
        "/api/v1/data-sources/import",
        data={"dataset_key": "anganwadi_nutrition", "dry_run": "true"},
        files={"file": ("bad.csv", io.BytesIO(bad_csv), "text/csv")},
        headers=h,
    )
    assert res_bad.status_code == 400

    # 2. Valid dry-run succeeds cleanly without modifying DB
    good_csv = b"anganwadi_id,anganwadi_name,village_code,district_code,taluk_code,children_screened,sam_cases,mam_cases\nAWC-TEST-001,Hanamaneri AWC,598623,524,5446,55,2,4\n"
    res_good = client.post(
        "/api/v1/data-sources/import",
        data={"dataset_key": "anganwadi_nutrition", "dry_run": "true"},
        files={"file": ("good.csv", io.BytesIO(good_csv), "text/csv")},
        headers=h,
    )
    assert res_good.status_code == 200
    assert res_good.json()["status"] == "VALIDATED"


def test_nutrition_integrations_and_binary_report_download(client, login_headers):
    h = login_headers("STATE_HEALTH_OFFICER")

    nut = client.get("/api/v1/nutrition/summary", headers=h).json()
    assert nut["total_centers"] == 480
    assert nut["children_screened"] > 0

    integ = client.get("/api/v1/integrations/status", headers=h).json()
    assert len(integ["integrations"]) >= 7
    assert integ["ai_engine"]["active_provider"] == "DETERMINISTIC_RULES_V2"

    rep = client.post(
        "/api/v1/reports/generate",
        json={"report_type": "HIGH_RISK_REGISTER", "district_code": 524, "format": "PDF"},
        headers=h,
    )
    assert rep.status_code == 200
    rep_id = rep.json()["report_id"]

    pdf_res = client.get(f"/api/v1/reports/{rep_id}/download", headers=h)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content[:4] == b"%PDF"

    # Invalid report_type rejected cleanly with 400
    bad_rep = client.post(
        "/api/v1/reports/generate",
        json={"report_type": "NON_EXISTENT_TYPE", "format": "CSV"},
        headers=h,
    )
    assert bad_rep.status_code == 400


def test_csv_formula_injection_sanitized_and_commit_message_present(client, login_headers):
    from app.core.csv_safety import sanitize_csv_cell

    assert sanitize_csv_cell("=CMD('calc')") == "'=CMD('calc')"
    assert sanitize_csv_cell("+1+1") == "'+1+1"
    assert sanitize_csv_cell("@SUM(A1:A2)") == "'@SUM(A1:A2)"
    assert sanitize_csv_cell("-12.5") == "-12.5"
    assert sanitize_csv_cell(-12.5) == -12.5

    dho_h = login_headers("DHO")
    # Dispatch mission with spreadsheet-formula payload & comma/quotes in mission_name
    bad_dispatch = client.post(
        "/api/v1/mmus/dispatch",
        json={
            "mmu_id": "KA-MMU-526-01",
            "village_code": 598623,
            "mission_name": "Wrong district vehicle",
            "scheduled_date": "2026-12-06",
        },
        headers=dho_h,
    )
    assert bad_dispatch.status_code == 403

    res_disp = client.post(
        "/api/v1/mmus/dispatch",
        json={
            "mmu_id": "KA-MMU-524-01",
            "village_code": 598623,
            "mission_name": "=HYPERLINK(\"http://evil\",\"Click\")",
            "scheduled_date": "2026-12-06",
        },
        headers=dho_h,
    )
    assert res_disp.status_code == 200

    csv_rep = client.post(
        "/api/v1/reports/generate",
        json={"report_type": "MMU_MISSION_LOG", "district_code": 524, "format": "CSV"},
        headers=dho_h,
    )
    assert csv_rep.status_code == 200
    csv_dl = client.get(f"/api/v1/reports/{csv_rep.json()['report_id']}/download", headers=dho_h)
    assert csv_dl.status_code == 200
    body_text = csv_dl.content.decode("utf-8")
    assert "'=HYPERLINK" in body_text

    # Non-dry-run CSV commit returns descriptive message for UI
    sys_h = login_headers("SYS_ADMIN")
    commit_csv = b"anganwadi_id,anganwadi_name,village_code,district_code,taluk_code,children_screened,sam_cases,mam_cases\nAWC-REG-001,Safe Regression AWC,598623,524,5446,45,1,2\n"
    res_commit = client.post(
        "/api/v1/data-sources/import",
        data={"dataset_key": "anganwadi_nutrition", "dry_run": "false"},
        files={"file": ("reg_commit.csv", io.BytesIO(commit_csv), "text/csv")},
        headers=sys_h,
    )
    assert res_commit.status_code == 200
    assert res_commit.json()["status"] == "COMMITTED"
    assert res_commit.json()["message"]
