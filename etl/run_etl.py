"""CLI wrapper for running the reproducible RuralPulse Extract -> Validate -> Transform -> Load pipeline."""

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
from app.etl.contracts import DATASET_CONTRACTS  # noqa: E402
from app.etl.runner import run_csv_etl  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="RuralPulse Extract -> Validate -> Transform -> Load CLI")
    parser.add_argument("--dataset", required=True, choices=sorted(DATASET_CONTRACTS.keys()), help="Target dataset key")
    parser.add_argument("--file", required=True, help="Path to CSV file")
    parser.add_argument("--dry-run", action="store_true", help="Validate only without modifying database")
    parser.add_argument("--no-rescore", action="store_true", help="Skip automatic vulnerability rescore after load")
    parser.add_argument("--report-out", default="", help="Optional JSON path to write validation/ETL summary")
    args = parser.parse_args()

    csv_path = Path(args.file)
    if not csv_path.exists():
        print(f"[ERROR] CSV file not found: {csv_path}", file=sys.stderr)
        return 2

    run_migrations()
    db = SessionLocal()
    try:
        ok, summary = run_csv_etl(
            db=db,
            dataset_key=args.dataset,
            filename=csv_path.name,
            csv_bytes=csv_path.read_bytes(),
            uploaded_by="etl_cli",
            user_role="SYS_ADMIN",
            dry_run=args.dry_run,
            rescore=not args.no_rescore,
        )
    finally:
        db.close()

    output_json = json.dumps(summary, indent=2, default=str)
    print(output_json)
    if args.report_out:
        Path(args.report_out).write_text(output_json, encoding="utf-8")

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
