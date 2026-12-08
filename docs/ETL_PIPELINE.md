# Reproducible ETL Pipeline Architecture

Implemented inside `backend/app/etl/` (`contracts.py`, `extractor.py`, `validator.py`, `transformer.py`, `loader.py`, `runner.py`) with CLI wrapper `etl/run_etl.py` and FastAPI integration via `backend/app/services/data_import_service.py`.

## Pipeline Stages: `Extract -> Validate -> Transform -> Load`

1. **Extract (`extractor.py`)**:
   - Reads UTF-8/UTF-8-SIG/Latin-1 bytes (`extract_csv_bytes`, `extract_csv_file`), strips headers and trailing blank rows, and assigns 1-based CSV `_row_num` tracking.
2. **Validate (`validator.py`)**:
   - Verifies required headers per `DATASET_CONTRACTS` (`anganwadi_nutrition`, `health_facilities`, `weather_hazards`, `village_demographics`, `village_accessibility`, `health_indicators`).
   - Enforces strict typing (`int`, `float`, `str`) without coercing empty cells to zero.
   - Detects `"not publicly available"` sentinels and preserves missing field counters.
   - Validates duplicate primary keys, valid LGD `village_code` and `district_code` foreign keys, Karnataka coordinate bounds (`11.5–18.6°N, 74.0–78.6°E`), numeric bounds, allowed enums, and cross-field rules (`screened <= registered`, `sam + mam <= screened`, `doctors_in_position <= sanctioned`, `under_5 + elderly <= population`).
   - Outputs structured `ValidationReport` containing exact rejected row numbers, field names, and error codes. Any invalid row aborts batch loading cleanly and logs `REJECTED` in `data_import_history`.
3. **Transform (`transformer.py`)**:
   - Normalizes enum casings (`facility_type`, `facility_status`, `heavy_rainfall_warning`, `flood_prone_indicator`) and attaches `_etl_source` / `_etl_processed_at` provenance without inventing missing metrics.
4. **Load (`loader.py`)**:
   - Supports **`dry_run=True`** (logs `DRY_RUN_VALIDATED` with zero DB mutation).
   - Creates a pre-import SQLite backup snapshot in `backend/backups/` (restorable via `POST /api/v1/data-sources/imports/{id}/rollback`).
   - Executes **idempotent transactional UPSERTs** keyed on primary key (`anganwadi_id`, `facility_id`, `village_code`, `district_code`) so re-running the same file updates records in-place (`rows_updated`) without duplicates.
   - Automatically triggers `rescore_affected_villages(...)` to recompute v2.0.0 10-D vulnerability scores for modified villages/districts.

## CLI Execution Example
```bash
# Dry-run validation (writes optional JSON report, zero DB mutation)
python etl/run_etl.py --dataset anganwadi_nutrition --file data/demo/demo_anganwadi_nutrition.csv --dry-run --report-out etl_report.json

# Idempotent transactional load + auto-rescore
python etl/run_etl.py --dataset anganwadi_nutrition --file data/demo/demo_anganwadi_nutrition.csv
```
