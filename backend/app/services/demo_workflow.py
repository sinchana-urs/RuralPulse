"""
Controlled Safe Demonstration Workflow Controller (`load` / `reset` / `status`).

Snapshots all potentially affected baseline domain and VulnerabilityScore records
across target demo villages and districts before loading synthetic demo records
from data/demo/, and atomically restores those exact baseline rows on `reset`
without touching data/datasets/ CSVs or destroying user accounts, missions, or
audit logs.
"""

import csv
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

from sqlalchemy.orm import Session

from app.config import settings
from app.etl.loader import rescore_affected_villages
from app.etl.runner import run_csv_etl
from app.models.domain import (
    AnganwadiNutrition,
    HealthFacility,
    HealthIndicators,
    LGDVillage,
    VillageAccessibility,
    VillageDemographics,
    VulnerabilityScore,
    WeatherHazard,
)
from app.services.audit_service import AuditLogger

DEMO_VILLAGE_CODES = [598623, 598625, 617547, 939730, 618842, 619602]
DEMO_DISTRICT_CODES = [524, 526, 531, 534, 545]
_RESTORE_FILENAME = "demo_baseline_restore.json"

_DEMO_IMPORT_PLAN = [
    ("health_facilities", "demo_health_facilities.csv"),
    ("village_demographics", "demo_village_demographics.csv"),
    ("village_accessibility", "demo_village_accessibility.csv"),
    ("health_indicators", "demo_health_indicators.csv"),
    ("weather_hazards", "demo_weather_hazards.csv"),
    ("anganwadi_nutrition", "demo_anganwadi_nutrition.csv"),
]


def _restore_file_path() -> Path:
    return Path(settings.DB_BACKUP_DIR) / _RESTORE_FILENAME


def _serialize_value(val: Any) -> Any:
    if isinstance(val, datetime):
        return val.isoformat()
    return val


def _serialize_model(obj: Any) -> Dict[str, Any]:
    return {
        col.name: _serialize_value(getattr(obj, col.name))
        for col in obj.__table__.columns
        if col.name != "id"
    }


def _parse_datetime(val: Any) -> Any:
    if val is None or isinstance(val, datetime):
        return val
    if isinstance(val, str) and val.strip():
        return datetime.fromisoformat(val)
    return None


def _collect_demo_scope(db: Session, demo_dir: Path) -> Tuple[Set[int], Set[int], Set[int]]:
    """
    Determines every village_code and district_code whose domain tables or
    VulnerabilityScore rows may be touched by loading data/demo/ CSVs.
    Returns (target_villages, target_districts, scope_score_villages).
    """
    target_villages: Set[int] = set(DEMO_VILLAGE_CODES)
    target_districts: Set[int] = set(DEMO_DISTRICT_CODES)

    if demo_dir.is_dir():
        for _, fname in _DEMO_IMPORT_PLAN:
            fp = demo_dir / fname
            if not fp.exists():
                continue
            with fp.open("r", encoding="utf-8", newline="") as fh:
                reader = csv.DictReader(fh)
                for row in reader:
                    raw_vc = (row.get("village_code") or "").strip()
                    raw_dc = (row.get("district_code") or "").strip()
                    if raw_vc.isdigit():
                        target_villages.add(int(raw_vc))
                    if raw_dc.isdigit():
                        target_districts.add(int(raw_dc))

    if target_villages:
        for (dc,) in db.query(LGDVillage.district_code).filter(LGDVillage.village_code.in_(target_villages)).all():
            if dc is not None:
                target_districts.add(int(dc))

    scope_villages: Set[int] = set(target_villages)
    if target_districts:
        for (vc,) in (
            db.query(LGDVillage.village_code)
            .filter(
                (LGDVillage.village_code.in_(target_villages))
                | (LGDVillage.district_code.in_(target_districts))
            )
            .all()
        ):
            scope_villages.add(int(vc))

    return target_villages, target_districts, scope_villages


def get_demo_status(db: Session, demo_dir: Path) -> Dict[str, Any]:
    restore_file = _restore_file_path()
    demo_facs = db.query(HealthFacility).filter(HealthFacility.facility_id.like("DEMO-FAC-%")).count()
    demo_awcs = db.query(AnganwadiNutrition).filter(AnganwadiNutrition.anganwadi_id.like("AWC-DEMO-%")).count()
    scores = (
        db.query(VulnerabilityScore)
        .filter(VulnerabilityScore.village_code.in_(DEMO_VILLAGE_CODES))
        .all()
    )
    return {
        "demo_active": restore_file.exists() or demo_facs > 0 or demo_awcs > 0,
        "restore_snapshot_present": restore_file.exists(),
        "demo_facilities_loaded": demo_facs,
        "demo_anganwadi_loaded": demo_awcs,
        "demo_dir": str(demo_dir),
        "scenario_villages": [
            {
                "village_code": s.village_code,
                "score": s.score,
                "risk_level": s.risk_level,
                "data_completeness_pct": s.data_completeness_pct,
            }
            for s in sorted(scores, key=lambda x: x.village_code)
        ],
    }


def _capture_baseline_snapshot(db: Session, restore_path: Path, demo_dir: Path) -> None:
    if restore_path.exists():
        # Preserve original pre-demo baseline snapshot across repeated loads or recovery
        return
    restore_path.parent.mkdir(parents=True, exist_ok=True)
    target_villages, target_districts, scope_score_villages = _collect_demo_scope(db, demo_dir)

    demo_rows = (
        db.query(VillageDemographics)
        .filter(VillageDemographics.village_code.in_(target_villages))
        .all()
        if target_villages
        else []
    )
    acc_rows = (
        db.query(VillageAccessibility)
        .filter(VillageAccessibility.village_code.in_(target_villages))
        .all()
        if target_villages
        else []
    )
    ind_rows = (
        db.query(HealthIndicators)
        .filter(HealthIndicators.district_code.in_(target_districts))
        .all()
        if target_districts
        else []
    )
    wx_rows = (
        db.query(WeatherHazard)
        .filter(WeatherHazard.district_code.in_(target_districts))
        .all()
        if target_districts
        else []
    )
    score_rows = (
        db.query(VulnerabilityScore)
        .filter(VulnerabilityScore.village_code.in_(scope_score_villages))
        .all()
        if scope_score_villages
        else []
    )

    snapshot = {
        "schema_version": 2,
        "target_village_codes": sorted(target_villages),
        "target_district_codes": sorted(target_districts),
        "scope_score_village_codes": sorted(scope_score_villages),
        "village_demographics": [_serialize_model(r) for r in sorted(demo_rows, key=lambda x: x.village_code)],
        "village_accessibility": [_serialize_model(r) for r in sorted(acc_rows, key=lambda x: x.village_code)],
        "health_indicators": [_serialize_model(r) for r in sorted(ind_rows, key=lambda x: x.district_code)],
        "weather_hazards": [_serialize_model(r) for r in sorted(wx_rows, key=lambda x: x.district_code)],
        "vulnerability_scores": [_serialize_model(r) for r in sorted(score_rows, key=lambda x: x.village_code)],
    }
    tmp_path = restore_path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    os.replace(tmp_path, restore_path)


def load_demo_scenarios(db: Session, demo_dir: Path, actor: str = "demo_cli") -> Dict[str, Any]:
    if not demo_dir.is_dir():
        raise FileNotFoundError(f"Demo dataset folder not found: {demo_dir}")

    _capture_baseline_snapshot(db, _restore_file_path(), demo_dir)

    import_results: List[Dict[str, Any]] = []
    for ds_key, fname in _DEMO_IMPORT_PLAN:
        fp = demo_dir / fname
        if not fp.exists():
            raise FileNotFoundError(f"Missing required demo file: {fp}")
        ok, res = run_csv_etl(
            db=db,
            dataset_key=ds_key,
            filename=fname,
            csv_bytes=fp.read_bytes(),
            uploaded_by=actor,
            user_role="SYS_ADMIN",
            dry_run=False,
            rescore=True,
        )
        if not ok:
            raise RuntimeError(f"Demo load failed on {fname}: {res}")
        import_results.append({"dataset_key": ds_key, "file": fname, "rows_inserted": res.get("rows_inserted"), "rows_updated": res.get("rows_updated")})

    rescore_affected_villages(db, set(DEMO_VILLAGE_CODES), set())

    AuditLogger.log_action(
        db=db,
        user_id=actor,
        user_role="SYS_ADMIN",
        action="DEMO_SCENARIOS_LOADED",
        resource="SYNTHETIC_DEMO_SUITE",
        target_record="DATA_DEMO",
        outcome="SUCCESS",
        details={"loaded_files": [x["file"] for x in import_results]},
    )

    status = get_demo_status(db, demo_dir)
    status["import_results"] = import_results
    return status


def _restore_domain_rows(
    db: Session,
    model_cls: Any,
    key_attr: str,
    rows: List[Dict[str, Any]],
    scope_keys: Set[int],
) -> int:
    key_col = getattr(model_cls, key_attr)
    existing_by_key = (
        {getattr(obj, key_attr): obj for obj in db.query(model_cls).filter(key_col.in_(scope_keys)).all()}
        if scope_keys
        else {}
    )
    snap_keys: Set[int] = set()
    restored = 0
    for row in rows:
        key_val = int(row[key_attr])
        snap_keys.add(key_val)
        obj = existing_by_key.get(key_val)
        if obj is not None:
            for k, val in row.items():
                setattr(obj, k, val)
        else:
            db.add(model_cls(**row))
        restored += 1

    # Remove any records introduced inside scope that did not exist before demo load
    extra_keys = set(existing_by_key.keys()) - snap_keys
    if extra_keys:
        db.query(model_cls).filter(key_col.in_(extra_keys)).delete(synchronize_session=False)
    return restored


def _restore_vulnerability_scores(
    db: Session,
    rows: List[Dict[str, Any]],
    scope_vcs: Set[int],
) -> int:
    existing_by_vc = (
        {
            s.village_code: s
            for s in db.query(VulnerabilityScore)
            .filter(VulnerabilityScore.village_code.in_(scope_vcs))
            .all()
        }
        if scope_vcs
        else {}
    )
    snap_vcs: Set[int] = set()
    restored = 0
    for row in rows:
        vc = int(row["village_code"])
        snap_vcs.add(vc)
        clean_row = dict(row)
        if "calculated_at" in clean_row:
            clean_row["calculated_at"] = _parse_datetime(clean_row["calculated_at"])

        vs_obj = existing_by_vc.get(vc)
        if vs_obj is not None:
            for k, val in clean_row.items():
                setattr(vs_obj, k, val)
        else:
            db.add(VulnerabilityScore(**clean_row))
        restored += 1

    extra_vcs = set(existing_by_vc.keys()) - snap_vcs
    if extra_vcs:
        db.query(VulnerabilityScore).filter(VulnerabilityScore.village_code.in_(extra_vcs)).delete(synchronize_session=False)
    return restored


def reset_demo_scenarios(db: Session, demo_dir: Path, actor: str = "demo_cli") -> Dict[str, Any]:
    restore_path = _restore_file_path()
    restored_rows = 0
    restored_scores = 0
    rescored = 0

    if restore_path.exists():
        snapshot = json.loads(restore_path.read_text(encoding="utf-8"))
        target_villages = set(snapshot.get("target_village_codes") or DEMO_VILLAGE_CODES)
        target_districts = set(snapshot.get("target_district_codes") or DEMO_DISTRICT_CODES)
        score_rows = snapshot.get("vulnerability_scores", [])
        scope_score_vcs = set(snapshot.get("scope_score_village_codes") or [r["village_code"] for r in score_rows])

        try:
            deleted_facs = (
                db.query(HealthFacility)
                .filter(HealthFacility.facility_id.like("DEMO-FAC-%"))
                .delete(synchronize_session=False)
            )
            deleted_awcs = (
                db.query(AnganwadiNutrition)
                .filter(AnganwadiNutrition.anganwadi_id.like("AWC-DEMO-%"))
                .delete(synchronize_session=False)
            )

            restored_rows += _restore_domain_rows(
                db, VillageDemographics, "village_code", snapshot.get("village_demographics", []), target_villages
            )
            restored_rows += _restore_domain_rows(
                db, VillageAccessibility, "village_code", snapshot.get("village_accessibility", []), target_villages
            )
            restored_rows += _restore_domain_rows(
                db, HealthIndicators, "district_code", snapshot.get("health_indicators", []), target_districts
            )
            restored_rows += _restore_domain_rows(
                db, WeatherHazard, "district_code", snapshot.get("weather_hazards", []), target_districts
            )

            if snapshot.get("schema_version", 1) >= 2:
                restored_scores = _restore_vulnerability_scores(db, score_rows, scope_score_vcs)
            else:
                # Legacy v1 snapshot fallback: rescore then apply whatever score rows exist
                rescored = rescore_affected_villages(db, target_villages, target_districts)
                restored_scores = _restore_vulnerability_scores(db, score_rows, {r["village_code"] for r in score_rows})

            db.commit()
        except Exception:
            db.rollback()
            raise

        # Unlink baseline snapshot ONLY after atomic DB restoration commits
        restore_path.unlink(missing_ok=True)
    else:
        # Idempotent cleanup if called repeatedly or only synthetic facilities/AWCs exist without snapshot
        try:
            deleted_facs = (
                db.query(HealthFacility)
                .filter(HealthFacility.facility_id.like("DEMO-FAC-%"))
                .delete(synchronize_session=False)
            )
            deleted_awcs = (
                db.query(AnganwadiNutrition)
                .filter(AnganwadiNutrition.anganwadi_id.like("AWC-DEMO-%"))
                .delete(synchronize_session=False)
            )
            db.commit()
        except Exception:
            db.rollback()
            raise

        if deleted_facs or deleted_awcs:
            rescored = rescore_affected_villages(db, set(DEMO_VILLAGE_CODES), set())

    AuditLogger.log_action(
        db=db,
        user_id=actor,
        user_role="SYS_ADMIN",
        action="DEMO_SCENARIOS_RESET",
        resource="SYNTHETIC_DEMO_SUITE",
        target_record="BASELINE_RESTORE",
        outcome="SUCCESS",
        details={
            "deleted_demo_facilities": deleted_facs,
            "deleted_demo_anganwadi": deleted_awcs,
            "restored_baseline_rows": restored_rows,
            "restored_score_rows": restored_scores,
            "rescored_villages": rescored,
        },
    )
    status = get_demo_status(db, demo_dir)
    status["restored_baseline_rows"] = restored_rows
    status["restored_score_rows"] = restored_scores
    status["rescored_villages"] = rescored
    return status
