"""CLI controller to safely load, inspect, or reset synthetic demo scenarios without touching baseline CSVs or user accounts."""

import argparse
import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_BACKEND_DIR = _REPO_ROOT / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.database import SessionLocal  # noqa: E402
from app.db_migrations import run_migrations  # noqa: E402
from app.services.demo_workflow import get_demo_status, load_demo_scenarios, reset_demo_scenarios  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="RuralPulse Controlled Demo Scenario Manager")
    parser.add_argument("--action", required=True, choices=["status", "load", "reset"], help="Operation to execute")
    parser.add_argument("--demo-dir", default="data/demo", help="Demo dataset directory relative to repo root")
    args = parser.parse_args()

    demo_dir = _REPO_ROOT / args.demo_dir
    run_migrations()
    db = SessionLocal()
    try:
        if args.action == "status":
            res = get_demo_status(db, demo_dir)
        elif args.action == "load":
            res = load_demo_scenarios(db, demo_dir)
        else:
            res = reset_demo_scenarios(db, demo_dir)
        print(json.dumps(res, indent=2, default=str))
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
