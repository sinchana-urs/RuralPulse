"""Orchestrator connecting Extract -> Validate -> Transform -> Load cleanly."""

import json
import logging
from typing import Any, Dict, Tuple

from sqlalchemy.orm import Session

from app.etl.contracts import DATASET_CONTRACTS
from app.etl.extractor import extract_csv_bytes
from app.etl.loader import load_transformed_records
from app.etl.transformer import transform_records
from app.etl.validator import validate_dataset
from app.models.domain import DataImportHistory, HealthFacility, LGDVillage

logger = logging.getLogger("ruralpulse_etl")


def run_csv_etl(
    db: Session,
    dataset_key: str,
    filename: str,
    csv_bytes: bytes,
    uploaded_by: str,
    user_role: str,
    dry_run: bool = False,
    rescore: bool = True,
) -> Tuple[bool, Dict[str, Any]]:
    """
    Executes the full reproducible Extract -> Validate -> Transform -> Load pipeline.
    Returns (success_bool, structured_processing_report).
    """
    if dataset_key not in DATASET_CONTRACTS:
        return False, {
            "error": f"Unsupported dataset_key '{dataset_key}'. Supported: {', '.join(DATASET_CONTRACTS.keys())}"
        }

    # 1. Extract
    extracted = extract_csv_bytes(csv_bytes, source_name=filename)

    # Load reference sets once per batch for deterministic FK checking
    valid_villages = {r[0] for r in db.query(LGDVillage.village_code).all()}
    valid_districts = {r[0] for r in db.query(LGDVillage.district_code).distinct().all()}
    valid_facilities = {r[0] for r in db.query(HealthFacility.facility_id).all()}

    # 2. Validate
    v_report = validate_dataset(
        extracted=extracted,
        dataset_key=dataset_key,
        valid_village_codes=valid_villages if valid_villages else None,
        valid_district_codes=valid_districts if valid_districts else None,
        valid_facility_ids=valid_facilities if valid_facilities else None,
    )

    if not v_report.schema_valid or v_report.total_rows == 0 or v_report.rejected_rows_count > 0:
        err_list = [r.to_dict() for r in v_report.rejected_rows[:50]]
        db.add(DataImportHistory(
            dataset_key=dataset_key,
            filename=filename,
            uploaded_by=uploaded_by,
            user_role=user_role,
            status="REJECTED",
            rows_total=v_report.total_rows,
            rows_inserted=0,
            rows_updated=0,
            rows_rejected=v_report.rejected_rows_count or (1 if not v_report.schema_valid else 0),
            validation_errors_json=json.dumps(err_list),
        ))
        db.commit()
        logger.warning(
            "ETL REJECTED: dataset=%s file=%s total=%d rejected=%d",
            dataset_key, filename, v_report.total_rows, v_report.rejected_rows_count,
        )
        return False, {
            "status": "REJECTED",
            "message": f"Validation failed cleanly. Rejected {v_report.rejected_rows_count} invalid record(s).",
            **v_report.to_summary(max_errors=50),
        }

    # 3. Transform
    transformed = transform_records(
        dataset_key=dataset_key,
        valid_records=v_report.valid_records,
        source_label=f"Validated ETL ({filename})",
    )

    if dry_run:
        hist = DataImportHistory(
            dataset_key=dataset_key,
            filename=filename,
            uploaded_by=uploaded_by,
            user_role=user_role,
            status="DRY_RUN_VALIDATED",
            rows_total=v_report.total_rows,
            rows_inserted=0,
            rows_updated=0,
            rows_rejected=0,
            validation_errors_json="[]",
        )
        db.add(hist)
        db.commit()
        return True, {
            "status": "VALIDATED",
            "dry_run": True,
            **v_report.to_summary(),
            "rows_valid": len(transformed),
            "message": "Dry-run passed schema, type, range, duplicate, and LGD FK checks. No DB changes written.",
        }

    # 4. Load (Transactional UPSERT + Rescore)
    inserted, updated, rescored, backup_path, import_id = load_transformed_records(
        db=db,
        dataset_key=dataset_key,
        records=transformed,
        filename=filename,
        uploaded_by=uploaded_by,
        user_role=user_role,
        total_rows=v_report.total_rows,
        rescore=rescore,
    )

    logger.info(
        "ETL COMMITTED: dataset=%s file=%s inserted=%d updated=%d rescored=%d",
        dataset_key, filename, inserted, updated, rescored,
    )
    return True, {
        "status": "COMMITTED",
        "dry_run": False,
        "import_id": import_id,
        **v_report.to_summary(),
        "rows_inserted": inserted,
        "rows_updated": updated,
        "villages_rescored": rescored,
        "backup_snapshot": backup_path,
        "message": f"Successfully imported {inserted} inserted and {updated} updated row(s) ({rescored} villages rescored).",
    }
