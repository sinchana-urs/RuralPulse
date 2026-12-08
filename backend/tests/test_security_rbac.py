import jwt
from datetime import datetime, timedelta, timezone

from app.config import settings
from app.services.auth_service import (
    decode_access_token,
    get_password_hash,
    validate_password_strength,
    verify_password,
)


def test_unauthenticated_access_blocked(client):
    protected_gets = [
        "/api/v1/geography/districts",
        "/api/v1/geography/villages",
        "/api/v1/facilities",
        "/api/v1/vulnerability/kpis",
        "/api/v1/recommendations",
        "/api/v1/mmus",
        "/api/v1/mmus/missions",
        "/api/v1/alerts",
        "/api/v1/nutrition/summary",
        "/api/v1/data-sources",
        "/api/v1/audit/logs",
        "/api/v1/audit/verify",
        "/api/v1/auth/users",
    ]
    for path in protected_gets:
        res = client.get(path)
        assert res.status_code == 401, f"Endpoint {path} allowed unauthenticated access ({res.status_code})"


def test_bcrypt_hashing_and_no_backdoor(client):
    hashed = get_password_hash("StrongPass99")
    assert hashed.startswith("$2b$")
    assert verify_password("StrongPass99", hashed) is True
    assert verify_password("admin123", hashed) is False
    # Rejects weak legacy SHA-256 hex digest formats
    assert verify_password("StrongPass99", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855") is False
    # Backdoor password against valid user must return 401
    res = client.post("/api/v1/auth/login", json={"email": "test_sysadmin@test.ruralpulse.local", "password": "admin123"})
    assert res.status_code == 401


def test_password_strength_blocks_weak_defaults():
    ok_weak, _ = validate_password_strength("admin123")
    assert ok_weak is False
    ok_short, _ = validate_password_strength("Ab1")
    assert ok_short is False
    ok_strong, _ = validate_password_strength("RuralHealth#2026")
    assert ok_strong is True


def test_jwt_issuer_enforcement():
    now = datetime.now(timezone.utc)
    forged_issuer_tok = jwt.encode(
        {"sub": "test_state_admin@test.ruralpulse.local", "jti": "jti-1", "iss": "untrusted-issuer", "exp": now + timedelta(minutes=10)},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    assert decode_access_token(forged_issuer_tok) is None


def test_token_revocation_on_logout(client):
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "test_state_officer@test.ruralpulse.local", "password": "TestUserPass#2026"},
    )
    assert login_res.status_code == 200
    tok = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {tok}"}
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
    # Reusing revoked token must fail
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_login_rate_limiting_after_repeated_failures(client, login_headers):
    sys_h = login_headers("SYS_ADMIN")
    create_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "lockout_probe@test.ruralpulse.local",
            "password": "LockoutProbe#2026",
            "full_name": "Lockout Probe User",
            "role": "DHO",
            "district_code": 524,
        },
        headers=sys_h,
    )
    assert create_res.status_code == 200

    for _ in range(5):
        r = client.post("/api/v1/auth/login", json={"email": "lockout_probe@test.ruralpulse.local", "password": "WrongPassword99"})
        assert r.status_code == 401

    locked_res = client.post("/api/v1/auth/login", json={"email": "lockout_probe@test.ruralpulse.local", "password": "LockoutProbe#2026"})
    assert locked_res.status_code == 429


def test_sysadmin_cannot_approve_clinical_or_mmu_operations(client, login_headers):
    headers = login_headers("SYS_ADMIN")

    res_rec = client.post("/api/v1/recommendations/1/review", json={"status": "APPROVED"}, headers=headers)
    assert res_rec.status_code == 403

    res_mmu = client.post(
        "/api/v1/mmus/dispatch",
        json={"mmu_id": "KA-MMU-524-01", "village_code": 598623, "mission_name": "Test", "scheduled_date": "2026-12-02"},
        headers=headers,
    )
    assert res_mmu.status_code == 403


def test_mmu_coordinator_cannot_self_approve_missions(client, login_headers):
    headers = login_headers("MMU_COORDINATOR")

    res = client.post(
        "/api/v1/mmus/dispatch",
        json={"mmu_id": "KA-MMU-524-01", "village_code": 598623, "mission_name": "Self Approved", "scheduled_date": "2026-12-02"},
        headers=headers,
    )
    assert res.status_code == 403


def test_cross_jurisdiction_isolation_for_dho_tho_phc(client, login_headers):
    dho_headers = login_headers("DHO")
    assert client.get("/api/v1/geography/villages?district_code=545", headers=dho_headers).status_code == 403
    assert client.get("/api/v1/vulnerability/kpis?district_code=545", headers=dho_headers).status_code == 403

    ok_res = client.get("/api/v1/geography/villages?district_code=524&limit=5", headers=dho_headers)
    assert ok_res.status_code == 200
    for item in ok_res.json():
        assert item["district_code"] == 524

    # THO Badami (district 524, taluk 5446) cannot query another taluk (e.g., 5447)
    tho_headers = login_headers("THO")
    assert client.get("/api/v1/geography/villages?district_code=524&taluk_code=5447", headers=tho_headers).status_code == 403

    # PHC MO scoped to KA-PHC-10011 returns that specific Badami facility
    phc_headers = login_headers("PHC_MO")
    assert client.get("/api/v1/geography/villages?district_code=534", headers=phc_headers).status_code == 403
    assert client.post("/api/v1/recommendations/1/review", json={"status": "APPROVED"}, headers=phc_headers).status_code == 403
    assert client.get("/api/v1/audit/logs", headers=phc_headers).status_code == 403

    phc_facs = client.get("/api/v1/facilities", headers=phc_headers).json()
    assert len(phc_facs) == 1
    assert phc_facs[0]["facility_id"] == "KA-PHC-10011"


def test_cross_jurisdiction_report_download_blocked(client, login_headers):
    state_h = login_headers("STATE_ADMIN")
    dho_h = login_headers("DHO")
    tho_h = login_headers("THO")
    phc_h = login_headers("PHC_MO")

    # Statewide report (district_code=None, taluk_code=None) must NOT be downloadable by scoped roles
    rep_all = client.post(
        "/api/v1/reports/generate",
        json={"report_type": "HIGH_RISK_REGISTER", "format": "CSV"},
        headers=state_h,
    )
    assert rep_all.status_code == 200
    rep_all_id = rep_all.json()["report_id"]
    assert client.get(f"/api/v1/reports/{rep_all_id}/download", headers=dho_h).status_code == 403
    assert client.get(f"/api/v1/reports/{rep_all_id}/download", headers=tho_h).status_code == 403
    assert client.get(f"/api/v1/reports/{rep_all_id}/download", headers=phc_h).status_code == 403

    # District-wide report (district_code=524, taluk_code=None) allowed for DHO(524) but blocked for THO(5446)
    rep_dist = client.post(
        "/api/v1/reports/generate",
        json={"report_type": "HIGH_RISK_REGISTER", "district_code": 524, "format": "CSV"},
        headers=dho_h,
    )
    assert rep_dist.status_code == 200
    rep_dist_id = rep_dist.json()["report_id"]
    assert client.get(f"/api/v1/reports/{rep_dist_id}/download", headers=dho_h).status_code == 200
    assert client.get(f"/api/v1/reports/{rep_dist_id}/download", headers=tho_h).status_code == 403


def test_role_jurisdiction_validation_and_weather_sync_rbac(client, login_headers):
    sys_h = login_headers("SYS_ADMIN")
    dho_h = login_headers("DHO")
    mmu_h = login_headers("MMU_COORDINATOR")

    # PHC_MO registration requires facility_id
    bad_phc = client.post(
        "/api/v1/auth/register",
        json={
            "email": "missing_fac_phc@test.ruralpulse.local",
            "password": "StrongPass#2026",
            "full_name": "Missing Facility Officer",
            "role": "PHC_MO",
            "district_code": 524,
            "taluk_code": 5446,
        },
        headers=sys_h,
    )
    assert bad_phc.status_code == 400

    # Updating a STATE_ADMIN user to THO without district/taluk must fail with 400
    users = client.get("/api/v1/auth/users", headers=sys_h).json()
    state_officer = [u for u in users if u["email"] == "test_state_officer@test.ruralpulse.local"][0]
    bad_patch = client.patch(
        f"/api/v1/auth/users/{state_officer['id']}",
        json={"role": "THO"},
        headers=sys_h,
    )
    assert bad_patch.status_code == 400

    # Scoped DHO / MMU_COORDINATOR cannot trigger global statewide weather sync
    assert client.post("/api/v1/alerts/sync-live-weather", headers=dho_h).status_code == 403
    assert client.post("/api/v1/alerts/sync-live-weather", headers=mmu_h).status_code == 403
