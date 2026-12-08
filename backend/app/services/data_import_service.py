"""Application CSV import service delegating directly to the modular app.etl pipeline."""

from typing import Any, Dict, Tuple

from sqlalchemy.orm import Session

from app.etl.contracts import DATASET_CONTRACTS
from app.etl.runner import run_csv_etl

DATASET_SPECS = DATASET_CONTRACTS


def validate_and_import_csv(
    db: Session,
    dataset_key: str,
    filename: str,
    csv_bytes: bytes,
    uploaded_by: str,
    user_role: str,
    dry_run: bool = False,
) -> Tuple[bool, Dict[str, Any]]:
    """
    Delegates CSV ingestion to the canonical Extract -> Validate -> Transform -> Load
    pipeline so web uploads and CLI ETL share identical validation and UPSERT logic.
    """
    return run_csv_etl(
        db=db,
        dataset_key=dataset_key,
        filename=filename,
        csv_bytes=csv_bytes,
        uploaded_by=uploaded_by,
        user_role=user_role,
        dry_run=dry_run,
        rescore=True,
    )
