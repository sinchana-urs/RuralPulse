import csv
import io
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import List
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.core.csv_safety import sanitize_csv_cell
from app.core.rbac import (
    ALL_ROLES,
    DATA_ADMIN_ROLES,
    get_client_ip,
    require_roles,
    resolve_jurisdiction_scope,
)
from app.database import SessionLocal, engine, get_db
from app.models.domain import (
    AnganwadiNutrition,
    DataAvailabilityMatrix,
    DataImportHistory,
    HealthFacility,
    LGDVillage,
    User,
    VulnerabilityScore,
)
from app.models.schemas import DataAvailabilityItem
from app.services.audit_service import AuditLogger
from app.services.data_import_service import DATASET_SPECS, validate_and_import_csv
from app.services.demo_workflow import get_demo_status, load_demo_scenarios, reset_demo_scenarios

router = APIRouter(prefix="/data-sources", tags=["Data Sources & Governance"])


@router.get("", response_model=List[DataAvailabilityItem])
def get_data_availability_matrix(
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    results = db.query(DataAvailabilityMatrix).all()
    return [
        DataAvailabilityItem(
            id=item.id,
            dataset=item.dataset,
            field=item.field,
            source_organization=item.source_organization,
            source_name=item.source_name,
            geographic_granularity=item.geographic_granularity,
            temporal_granularity=item.temporal_granularity,
            publicly_accessible=item.publicly_accessible,
            missingness=item.missingness,
            access_requirements=item.access_requirements,
        )
        for item in results
    ]


@router.get("/specs")
def get_import_dataset_specs(current_user: User = Depends(require_roles(ALL_ROLES))):
    """Returns supported validated CSV schemas for authorized data imports."""
    return [
        {
            "dataset_key": k,
            "label": v["label"],
            "required_columns": v["required_columns"],
            "requires_valid_village": v["requires_valid_village"],
        }
        for k, v in DATASET_SPECS.items()
    ]


@router.get("/imports")
def get_import_history(
    current_user: User = Depends(require_roles(DATA_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    rows = db.query(DataImportHistory).order_by(DataImportHistory.id.desc()).limit(50).all()
    return [
        {
            "id": r.id,
            "dataset_key": r.dataset_key,
            "filename": r.filename,
            "uploaded_by": r.uploaded_by,
            "user_role": r.user_role,
            "status": r.status,
            "rows_total": r.rows_total,
            "rows_inserted": r.rows_inserted,
            "rows_updated": r.rows_updated,
            "rows_rejected": r.rows_rejected,
            "validation_errors": json.loads(r.validation_errors_json or "[]"),
            "backup_snapshot": os.path.basename(r.backup_snapshot) if r.backup_snapshot else None,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/import")
async def import_validated_csv(
    request: Request,
    dataset_key: str = Form(...),
    dry_run: bool = Form(False),
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles(DATA_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    """
    Validates uploaded CSV against required columns, duplicate keys, and LGD village_code
    master integrity. Automatically snapshots SQLite before committing changes.
    """
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted for validated data import.")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="CSV upload exceeds 10 MB safety limit.")

    ok, result = validate_and_import_csv(
        db=db,
        dataset_key=dataset_key,
        filename=file.filename,
        csv_bytes=content,
        uploaded_by=current_user.email,
        user_role=current_user.role,
        dry_run=dry_run,
    )

    AuditLogger.log_action(
        db=db,
        user_id=current_user.email,
        user_role=current_user.role,
        action="DATA_CSV_IMPORT_DRY_RUN" if dry_run else "DATA_CSV_IMPORT",
        resource=dataset_key,
        target_record=file.filename,
        outcome="SUCCESS" if ok else "FAILURE",
        details=result,
        ip_address=get_client_ip(request),
        request_method=request.method,
        request_path=request.url.path,
    )

    if not ok:
        raise HTTPException(status_code=400, detail=result)
    return result


@router.post("/imports/{import_id}/rollback")
def rollback_import_snapshot(
    import_id: int,
    request: Request,
    current_user: User = Depends(require_roles(DATA_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    hist = db.query(DataImportHistory).filter(DataImportHistory.id == import_id).first()
    if not hist:
        raise HTTPException(status_code=404, detail="Import record not found.")
    if hist.status != "COMMITTED" or not hist.backup_snapshot:
        raise HTTPException(status_code=400, detail="No restorable pre-import backup snapshot available for this record.")
    snapshot_path = Path(hist.backup_snapshot).resolve()
    backup_root = Path(settings.DB_BACKUP_DIR).resolve()
    if not snapshot_path.is_relative_to(backup_root):
        raise HTTPException(status_code=400, detail="Backup snapshot path outside authorized backup directory.")
    if not snapshot_path.exists():
        raise HTTPException(status_code=404, detail="Backup snapshot file no longer exists on disk.")

    db_url = settings.DATABASE_URL
    if not db_url.startswith("sqlite:///"):
        raise HTTPException(status_code=400, detail="Snapshot rollback is only supported for local SQLite storage.")

    dataset_key = hist.dataset_key
    actor_email = current_user.email
    actor_role = current_user.role
    snapshot_name = snapshot_path.name
    db_path = db_url.replace("sqlite:///", "", 1)

    db.close()
    engine.dispose()
    shutil.copy2(str(snapshot_path), db_path)

    # Log rollback cleanly against a fresh session bound to the restored SQLite file
    restored_db = SessionLocal()
    try:
        AuditLogger.log_action(
            db=restored_db,
            user_id=actor_email,
            user_role=actor_role,
            action="DATA_IMPORT_ROLLBACK",
            resource=dataset_key,
            target_record=f"IMPORT_{import_id}",
            outcome="SUCCESS",
            details={"restored_snapshot": snapshot_name},
            ip_address=get_client_ip(request),
            request_method=request.method,
            request_path=request.url.path,
        )
    finally:
        restored_db.close()

    return {
        "status": "ROLLED_BACK",
        "import_id": import_id,
        "restored_snapshot": snapshot_name,
    }


@router.get("/export/{dataset_key}")
def export_authorized_dataset(
    dataset_key: str,
    request: Request,
    limit: int = 1000,
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    """Exports jurisdiction-filtered dataset extract cleanly in CSV format."""
    eff_dist, eff_taluk = resolve_jurisdiction_scope(current_user, None, None, db=db, request=request)
    output = io.StringIO()
    writer = csv.writer(output)
    safe_limit = min(max(1, limit), 5000)

    if dataset_key == "vulnerability_scores":
        q = db.query(LGDVillage, VulnerabilityScore).join(VulnerabilityScore, LGDVillage.village_code == VulnerabilityScore.village_code)
        if eff_dist is not None:
            q = q.filter(LGDVillage.district_code == eff_dist)
        if eff_taluk is not None:
            q = q.filter(LGDVillage.taluk_code == eff_taluk)
        rows = q.order_by(VulnerabilityScore.score.desc()).limit(safe_limit).all()
        writer.writerow(["village_code", "village_name", "district_code", "district_name", "taluk_name", "score", "risk_level", "scoring_version", "data_completeness_pct"])
        for v, s in rows:
            writer.writerow([sanitize_csv_cell(x) for x in [v.village_code, v.village_name, v.district_code, v.district_name, v.taluk_name, s.score, s.risk_level, s.scoring_version, s.data_completeness_pct]])
    elif dataset_key == "health_facilities":
        q = db.query(HealthFacility)
        if eff_dist is not None:
            q = q.filter(HealthFacility.district_code == eff_dist)
        if eff_taluk is not None:
            q = q.filter(HealthFacility.taluk_code == eff_taluk)
        rows = q.limit(safe_limit).all()
        writer.writerow(["facility_id", "facility_name", "facility_type", "district_code", "taluk_code", "beds", "doctors_in_position", "facility_status"])
        for f in rows:
            writer.writerow([sanitize_csv_cell(x) for x in [f.facility_id, f.facility_name, f.facility_type, f.district_code, f.taluk_code, f.beds, f.doctors_in_position, f.facility_status]])
    elif dataset_key == "anganwadi_nutrition":
        q = db.query(AnganwadiNutrition)
        if eff_dist is not None:
            q = q.filter(AnganwadiNutrition.district_code == eff_dist)
        if eff_taluk is not None:
            q = q.filter(AnganwadiNutrition.taluk_code == eff_taluk)
        rows = q.limit(safe_limit).all()
        writer.writerow(["anganwadi_id", "anganwadi_name", "village_code", "district_code", "taluk_code", "children_screened", "sam_cases", "mam_cases"])
        for a in rows:
            writer.writerow([sanitize_csv_cell(x) for x in [a.anganwadi_id, a.anganwadi_name, a.village_code, a.district_code, a.taluk_code, a.children_screened, a.sam_cases, a.mam_cases]])
    else:
        raise HTTPException(status_code=400, detail="Unsupported export key. Use: vulnerability_scores, health_facilities, or anganwadi_nutrition.")

    AuditLogger.log_action(
        db=db,
        user_id=current_user.email,
        user_role=current_user.role,
        action="DATA_EXPORT",
        resource=dataset_key,
        outcome="SUCCESS",
        details={"district_filter": eff_dist, "taluk_filter": eff_taluk},
        ip_address=get_client_ip(request),
        request_method=request.method,
        request_path=request.url.path,
    )

    output.seek(0)
    filename = f"ruralpulse_{dataset_key}_{datetime.now(timezone.utc).strftime('%Y%m%d')}.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _ensure_demo_workflow_allowed() -> Path:
    if not settings.DEMO_MODE or settings.ENVIRONMENT.lower() == "production":
        raise HTTPException(
            status_code=403,
            detail="Controlled demo scenario workflow is disabled outside non-production DEMO_MODE.",
        )
    return Path(settings.DATASETS_DIR).parent / "demo"


@router.get("/demo/status")
def demo_workflow_status(
    current_user: User = Depends(require_roles(DATA_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    demo_dir = _ensure_demo_workflow_allowed()
    return get_demo_status(db, demo_dir)


@router.post("/demo/load")
def demo_workflow_load(
    current_user: User = Depends(require_roles(DATA_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    demo_dir = _ensure_demo_workflow_allowed()
    try:
        return load_demo_scenarios(db, demo_dir, actor=current_user.email)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/demo/reset")
def demo_workflow_reset(
    current_user: User = Depends(require_roles(DATA_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    demo_dir = _ensure_demo_workflow_allowed()
    try:
        return reset_demo_scenarios(db, demo_dir, actor=current_user.email)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
