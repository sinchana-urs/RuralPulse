"""Validate stage: schema, types, ranges, IDs, coordinates, duplicates, and cross-field rules."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

from app.etl.contracts import (
    DATASET_CONTRACTS,
    KARNATAKA_LAT_BOUNDS,
    KARNATAKA_LON_BOUNDS,
    PROTECTED_SENTINEL_PHRASE,
)
from app.etl.extractor import ExtractedDataset
from app.services.geo_alignment import DISTRICT_BOUNDS


@dataclass
class RejectedRow:
    row_number: int
    identifier: str
    field: str
    error_code: str
    reason: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "row_number": self.row_number,
            "identifier": self.identifier,
            "field": self.field,
            "error_code": self.error_code,
            "reason": self.reason,
        }


@dataclass
class ValidationReport:
    dataset_key: str
    source_name: str
    schema_valid: bool
    missing_columns: List[str] = field(default_factory=list)
    total_rows: int = 0
    valid_rows_count: int = 0
    rejected_rows_count: int = 0
    duplicate_keys_count: int = 0
    missing_field_counts: Dict[str, int] = field(default_factory=dict)
    protected_sentinel_counts: Dict[str, int] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)
    rejected_rows: List[RejectedRow] = field(default_factory=list)
    valid_records: List[Dict[str, Any]] = field(default_factory=list)

    def to_summary(self, max_errors: int = 25) -> Dict[str, Any]:
        return {
            "dataset_key": self.dataset_key,
            "source_name": self.source_name,
            "schema_valid": self.schema_valid,
            "missing_columns": self.missing_columns,
            "total_rows": self.total_rows,
            "valid_rows": self.valid_rows_count,
            "rejected_rows": self.rejected_rows_count,
            "duplicate_keys_detected": self.duplicate_keys_count,
            "missing_field_counts": self.missing_field_counts,
            "protected_sentinel_counts": self.protected_sentinel_counts,
            "warnings": self.warnings,
            "validation_errors": [r.to_dict() for r in self.rejected_rows[:max_errors]],
        }


def _parse_typed(raw: Optional[str], expected_type: str) -> tuple[bool, Any]:
    """Converts string to expected type, returning None for empty strings (no silent zero fill)."""
    if raw is None or raw.strip() == "":
        return True, None
    val = raw.strip()
    if PROTECTED_SENTINEL_PHRASE in val.lower():
        return True, None
    try:
        if expected_type == "int":
            f = float(val)
            if not f.is_integer():
                return False, val
            return True, int(f)
        if expected_type == "float":
            return True, float(val)
        return True, val
    except (ValueError, TypeError):
        return False, val


def validate_dataset(
    extracted: ExtractedDataset,
    dataset_key: str,
    valid_village_codes: Optional[Set[int]] = None,
    valid_district_codes: Optional[Set[int]] = None,
    valid_facility_ids: Optional[Set[str]] = None,
) -> ValidationReport:
    if dataset_key not in DATASET_CONTRACTS:
        raise ValueError(f"Unsupported dataset_key '{dataset_key}'.")

    contract = DATASET_CONTRACTS[dataset_key]
    req_cols = contract["required_columns"]
    missing_cols = [c for c in req_cols if c not in extracted.headers]

    report = ValidationReport(
        dataset_key=dataset_key,
        source_name=extracted.source_name,
        schema_valid=(len(missing_cols) == 0),
        missing_columns=missing_cols,
        total_rows=len(extracted.rows),
    )

    if missing_cols:
        report.rejected_rows.append(
            RejectedRow(
                row_number=1,
                identifier="HEADER",
                field=",".join(missing_cols),
                error_code="MISSING_REQUIRED_COLUMNS",
                reason=f"CSV header missing required columns: {', '.join(missing_cols)}",
            )
        )
        report.rejected_rows_count = len(extracted.rows)
        return report

    if not extracted.rows:
        report.warnings.append("CSV contains headers only (0 data rows).")
        return report

    seen_pks: Set[str] = set()
    pk_col = contract.get("pk_col")
    types_spec: Dict[str, str] = contract.get("types", {})
    ranges_spec: Dict[str, tuple[float, float]] = contract.get("ranges", {})
    allowed_spec: Dict[str, Set[str]] = contract.get("allowed_values", {})
    cross_checks: List[str] = contract.get("cross_checks", [])

    for row in extracted.rows:
        row_num = int(row.get("_row_num", "0"))
        row_ident = str(row.get(pk_col or "village_code") or f"row_{row_num}")
        typed: Dict[str, Any] = {"_missing_fields": [], "_sentinel_fields": []}
        row_errors: List[RejectedRow] = []

        # Preserve raw unmapped columns as strings alongside typed columns
        for k, v in row.items():
            if k == "_row_num":
                continue
            if PROTECTED_SENTINEL_PHRASE in (v or "").lower():
                typed["_sentinel_fields"].append(k)
                report.protected_sentinel_counts[k] = report.protected_sentinel_counts.get(k, 0) + 1

        # 1. Required non-blank checks & typed parsing
        for col in set(req_cols) | set(types_spec.keys()):
            if col not in row and col not in req_cols:
                continue
            raw_val = row.get(col, "")
            expected_t = types_spec.get(col, "str")
            ok, parsed = _parse_typed(raw_val, expected_t)
            if not ok:
                row_errors.append(
                    RejectedRow(row_num, row_ident, col, "TYPE_MISMATCH", f"Expected {expected_t}, got '{raw_val}'.")
                )
                typed[col] = None
                continue
            if parsed is None:
                typed["_missing_fields"].append(col)
                report.missing_field_counts[col] = report.missing_field_counts.get(col, 0) + 1
                if col in req_cols:
                    row_errors.append(
                        RejectedRow(row_num, row_ident, col, "MISSING_REQUIRED_VALUE", f"Required field '{col}' is empty or protected sentinel.")
                    )
            typed[col] = parsed

        # Carry forward extra string metadata columns (e.g., source, reporting_period, provenance)
        for k, v in row.items():
            if k not in typed and k != "_row_num":
                typed[k] = v if v != "" else None

        # 2. Primary key duplicate detection
        if pk_col and typed.get(pk_col) is not None:
            pk_key = str(typed[pk_col]).strip()
            if pk_key in seen_pks:
                report.duplicate_keys_count += 1
                row_errors.append(
                    RejectedRow(row_num, row_ident, pk_col, "DUPLICATE_PRIMARY_KEY", f"Duplicate {pk_col} '{pk_key}' within batch.")
                )
            else:
                seen_pks.add(pk_key)

        # 3. Foreign key / Geographic identifier checks
        vc = typed.get("village_code")
        if contract.get("requires_valid_village") and valid_village_codes is not None:
            if vc is None or vc not in valid_village_codes:
                row_errors.append(
                    RejectedRow(row_num, row_ident, "village_code", "UNKNOWN_LGD_VILLAGE", f"LGD village_code {vc} not found in Karnataka master.")
                )

        dc = typed.get("district_code")
        if contract.get("requires_valid_district"):
            known_dists = valid_district_codes or set(DISTRICT_BOUNDS.keys())
            if dc is None or dc not in known_dists:
                row_errors.append(
                    RejectedRow(row_num, row_ident, "district_code", "UNKNOWN_DISTRICT_CODE", f"District code {dc} is not a recognized Karnataka LGD district.")
                )

        # Cross-dataset facility reference check (non-blocking warning vs hard rejection)
        nearest_phc = typed.get("nearest_phc_id")
        if nearest_phc and valid_facility_ids is not None and nearest_phc not in valid_facility_ids:
            report.warnings.append(f"Row {row_num}: nearest_phc_id '{nearest_phc}' missing from health_facilities master.")

        # 4. Geographic coordinate bounds checks (explicit check; never silently invent exact village coords)
        lat = typed.get("latitude")
        lon = typed.get("longitude")
        if (lat is not None and lon is None) or (lon is not None and lat is None):
            row_errors.append(
                RejectedRow(row_num, row_ident, "latitude/longitude", "PARTIAL_COORDINATES", "Latitude and longitude must both be supplied together.")
            )
        elif lat is not None and lon is not None:
            if not (KARNATAKA_LAT_BOUNDS[0] <= lat <= KARNATAKA_LAT_BOUNDS[1] and KARNATAKA_LON_BOUNDS[0] <= lon <= KARNATAKA_LON_BOUNDS[1]):
                row_errors.append(
                    RejectedRow(
                        row_num, row_ident, "latitude/longitude", "COORDINATE_OUT_OF_BOUNDS",
                        f"Coordinate ({lat}, {lon}) lies outside Karnataka bounds {KARNATAKA_LAT_BOUNDS} / {KARNATAKA_LON_BOUNDS}."
                    )
                )

        # 5. Numeric range checks
        for col, (lo, hi) in ranges_spec.items():
            val = typed.get(col)
            if isinstance(val, (int, float)) and not (lo <= float(val) <= hi):
                row_errors.append(
                    RejectedRow(row_num, row_ident, col, "OUT_OF_RANGE", f"'{col}' value {val} must be within [{lo}, {hi}].")
                )

        # 6. Allowed enum checks
        for col, allowed_set in allowed_spec.items():
            val = typed.get(col)
            if val is not None and str(val).strip().upper() not in allowed_set:
                row_errors.append(
                    RejectedRow(row_num, row_ident, col, "INVALID_ENUM_VALUE", f"'{col}' value '{val}' not in {sorted(allowed_set)}.")
                )

        # 7. Cross-field domain consistency checks
        if "screened_le_registered" in cross_checks:
            reg = typed.get("children_registered")
            scr = typed.get("children_screened")
            if reg is not None and scr is not None and scr > reg:
                row_errors.append(
                    RejectedRow(row_num, row_ident, "children_screened", "LOGICAL_INCONSISTENCY", f"children_screened ({scr}) cannot exceed children_registered ({reg}).")
                )

        if "malnutrition_le_screened" in cross_checks:
            scr = typed.get("children_screened")
            sam = typed.get("sam_cases") or 0
            mam = typed.get("mam_cases") or 0
            if scr is not None and (sam + mam) > scr:
                row_errors.append(
                    RejectedRow(row_num, row_ident, "sam_cases/mam_cases", "LOGICAL_INCONSISTENCY", f"SAM ({sam}) + MAM ({mam}) exceeds screened children ({scr}).")
                )

        if "doctors_pos_le_sanctioned" in cross_checks:
            ds = typed.get("doctors_sanctioned")
            dp = typed.get("doctors_in_position")
            if ds is not None and dp is not None and dp > ds:
                row_errors.append(
                    RejectedRow(row_num, row_ident, "doctors_in_position", "LOGICAL_INCONSISTENCY", f"doctors_in_position ({dp}) exceeds doctors_sanctioned ({ds}).")
                )

        if "nurses_pos_le_sanctioned" in cross_checks:
            ns = typed.get("nurses_sanctioned")
            np_val = typed.get("nurses_in_position")
            if ns is not None and np_val is not None and np_val > ns:
                row_errors.append(
                    RejectedRow(row_num, row_ident, "nurses_in_position", "LOGICAL_INCONSISTENCY", f"nurses_in_position ({np_val}) exceeds nurses_sanctioned ({ns}).")
                )

        if "subpopulations_le_population" in cross_checks:
            pop = typed.get("population")
            u5 = typed.get("children_under_5") or 0
            eld = typed.get("elderly_population") or 0
            if pop is not None and (u5 + eld) > pop:
                row_errors.append(
                    RejectedRow(row_num, row_ident, "population", "LOGICAL_INCONSISTENCY", f"children_under_5 ({u5}) + elderly ({eld}) exceeds total population ({pop}).")
                )

        if row_errors:
            report.rejected_rows.extend(row_errors)
            report.rejected_rows_count += 1
        else:
            report.valid_records.append(typed)
            report.valid_rows_count += 1

    return report
