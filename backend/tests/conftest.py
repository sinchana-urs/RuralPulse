"""Pytest session fixture providing an isolated temporary SQLite database and clean test personas."""

import atexit
import os
import shutil
import tempfile
from pathlib import Path

import pytest

_BACKEND_DIR = Path(__file__).resolve().parent.parent
_TEST_TMP_DIR = Path(tempfile.mkdtemp(prefix="ruralpulse_pytest_"))
_TEST_DB_PATH = _TEST_TMP_DIR / "test_karnataka_health.db"
_LIVE_DB_PATH = _BACKEND_DIR / "karnataka_health.db"

if _LIVE_DB_PATH.exists():
    shutil.copy2(_LIVE_DB_PATH, _TEST_DB_PATH)

# Configure isolated test environment BEFORE importing application modules
os.environ["ENVIRONMENT"] = "test"
os.environ["DEMO_MODE"] = "false"
os.environ["SECRET_KEY"] = "pytest-isolated-signing-key-at-least-32-chars"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH.as_posix()}"
os.environ["AUDIT_ARCHIVE_PATH"] = str(_TEST_TMP_DIR / "audit_archive.jsonl")
os.environ["DB_BACKUP_DIR"] = str(_TEST_TMP_DIR / "backups")

from fastapi.testclient import TestClient  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.db_migrations import run_migrations  # noqa: E402
from app.main import app  # noqa: E402
from app.models.domain import LGDVillage, User  # noqa: E402
from app.seed_data import seed_database  # noqa: E402
from app.services.auth_service import get_password_hash  # noqa: E402

TEST_PASSWORD = "TestUserPass#2026"

TEST_PERSONAS = [
    ("test_state_admin@test.ruralpulse.local", "Test State Admin", "STATE_ADMIN", None, None, None),
    ("test_state_officer@test.ruralpulse.local", "Test State Health Officer", "STATE_HEALTH_OFFICER", None, None, None),
    ("test_dho@test.ruralpulse.local", "Test DHO Bagalkote", "DHO", 524, None, None),
    ("test_tho@test.ruralpulse.local", "Test THO Badami", "THO", 524, 5446, None),
    ("test_phc@test.ruralpulse.local", "Test PHC MO Badami", "PHC_MO", 524, 5446, "KA-PHC-10011"),
    ("test_mmu@test.ruralpulse.local", "Test MMU Coordinator", "MMU_COORDINATOR", 524, None, None),
    ("test_sysadmin@test.ruralpulse.local", "Test Sys Admin", "SYS_ADMIN", None, None, None),
]


def _ensure_test_db_ready() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        village_count = db.query(LGDVillage).count()
    finally:
        db.close()

    if village_count == 0:
        seed_database()
    else:
        run_migrations()

    db = SessionLocal()
    try:
        hashed = get_password_hash(TEST_PASSWORD)
        for email, full_name, role, dist_code, taluk_code, fac_id in TEST_PERSONAS:
            existing = db.query(User).filter(User.email == email).first()
            if existing:
                existing.hashed_password = hashed
                existing.role = role
                existing.district_code = dist_code
                existing.taluk_code = taluk_code
                existing.facility_id = fac_id
                existing.is_active = True
                existing.failed_login_attempts = 0
            else:
                db.add(User(
                    email=email,
                    hashed_password=hashed,
                    full_name=full_name,
                    role=role,
                    district_code=dist_code,
                    taluk_code=taluk_code,
                    facility_id=fac_id,
                    is_active=True,
                    is_demo=False,
                ))
        db.commit()
    finally:
        db.close()


_ensure_test_db_ready()


def _cleanup_tmp() -> None:
    engine.dispose()
    shutil.rmtree(_TEST_TMP_DIR, ignore_errors=True)


atexit.register(_cleanup_tmp)


@pytest.fixture(scope="session")
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture(scope="session")
def login_headers(client: TestClient):
    role_map = {role: email for email, _, role, _, _, _ in TEST_PERSONAS}
    tokens = {}

    def _get_headers(role: str) -> dict:
        if role not in tokens:
            res = client.post(
                "/api/v1/auth/login",
                json={"email": role_map[role], "password": TEST_PASSWORD},
            )
            assert res.status_code == 200, f"Login failed for {role}: {res.text}"
            tokens[role] = res.json()["access_token"]
        return {"Authorization": f"Bearer {tokens[role]}"}

    return _get_headers
