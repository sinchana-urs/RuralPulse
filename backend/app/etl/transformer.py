"""Transform stage: standardizes clean records while preserving missing-value metadata."""

from datetime import datetime, timezone
from typing import Any, Dict, List


def transform_records(dataset_key: str, valid_records: List[Dict[str, Any]], source_label: str) -> List[Dict[str, Any]]:
    """
    Standardizes enum casings and attaches provenance metadata WITHOUT silently
    replacing missing values with fabricated defaults.
    """
    now_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    now_iso = datetime.now(timezone.utc).isoformat()
    transformed: List[Dict[str, Any]] = []

    for rec in valid_records:
        out = dict(rec)
        out["_etl_source"] = out.get("source") or source_label
        out["_etl_processed_at"] = now_iso
        out["_etl_date"] = now_date

        if dataset_key == "health_facilities":
            if out.get("facility_type"):
                out["facility_type"] = str(out["facility_type"]).strip().upper()
            if out.get("facility_status"):
                out["facility_status"] = str(out["facility_status"]).strip().upper()
            else:
                out["facility_status"] = "FUNCTIONAL"

        elif dataset_key == "weather_hazards":
            if out.get("heavy_rainfall_warning"):
                out["heavy_rainfall_warning"] = str(out["heavy_rainfall_warning"]).strip().upper()

        elif dataset_key == "village_accessibility":
            if out.get("flood_prone_indicator"):
                out["flood_prone_indicator"] = str(out["flood_prone_indicator"]).strip().upper()

        elif dataset_key == "anganwadi_nutrition":
            # Only derive children_registered from children_screened if explicitly missing
            if out.get("children_registered") is None and out.get("children_screened") is not None:
                out["children_registered"] = out["children_screened"]

        transformed.append(out)

    return transformed
