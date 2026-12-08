# Canonical CSV Data Quality & Consistency Report

Audited read-only across all 11 CSVs in `data/datasets/` (zero edits made to original source files).

## 1. Structural & Integrity Summary

| Dataset | Rows | Cols | Empty Cells | Exact Dups | PK Dups | Unknown FK (`village`/`district`/`facility`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `01_lgd_karnataka_administrative_master.csv` | 30,771 | 16 | 0 | 0 | 0 (`village_code`) | 0 |
| `02_karnataka_village_demographics_infrastructure.csv` | 30,771 | 17 | 0 | 0 | 0 | 0 |
| `03_karnataka_health_facility_master.csv` | 720 | 19 | 0 | 0 | 0 | 0 |
| `04_karnataka_health_service_utilization.csv` | 720 | 19 | 0 | 0 | 0 | 0 |
| `05_karnataka_health_indicators.csv` | 31 | 16 | 0 | 0 | 0 (`district_code`) | 0 |
| `06_karnataka_anganwadi_nutrition.csv` | 480 | 21 | 0 | 0 | 0 | 0 |
| `07_karnataka_weather_hazard_realtime.csv` | 31 | 19 | 0 | 0 | 0 (`district_code`) | 0 |
| `08_karnataka_village_health_accessibility.csv` | 30,771 | 15 | 0 | 0 | 0 | **10,811 missing `nearest_phc_id` refs** |
| `09_karnataka_health_operational_resources.csv` | 20 | 15 | 0* | 0 | 0 | 0 |
| `10_karnataka_mmu_operations.csv` | 10 | 16 | 0* | 0 | 0 | 0 |
| `11_karnataka_health_data_availability_matrix.csv` | 10 | 17 | 0 | 0 | 0 | N/A |

*\*Note: Datasets 09 and 10 contain 0 blank cells because restricted fields carry explicit sentinel text `"Not publicly available / Authorized government access required"` across 100% of restricted columns.*

## 2. Key Anomalies, Outliers & Coverage Gaps Identified

1. **Out-of-Bounds Coordinates in Source `01_` Master**:
   - **4,764 of 30,771 rows (15.5%)** in `01_lgd_karnataka_administrative_master.csv` exceed Karnataka's state bounding box (`11.5–18.6°N, 74.0–78.6°E`, reaching `19.218°N, 79.758°E` due to synthetic grid generation offsets in `etl/build_karnataka_healthcare_data_foundation.py`).
   - Within SQLite (`lgd_villages`), **30,373 villages (98.7%)** required district-bounded centroid alignment (`DISTRICT_BOUNDED_CENTROID_ESTIMATE`), with only **398 villages (1.3%)** matching `LGD_MASTER_SOURCE`.
2. **Broken `nearest_phc_id` Foreign Keys (`08_` -> `03_`)**:
   - **10,811 of 30,771 villages (35.1%)** in `08_` reference a `nearest_phc_id` (e.g., `KA-PHC-10034`) absent from the 720-row `03_` facility table. When scoring runs (`seed_data.py` / `loader.py`), district fallback facility utilization/staffing applies where available, while `10,729` villages previously scored with `70.0%` completeness when strict exact facility match was empty.
3. **Lack of Variance in `08_` Road & Flood Fields**:
   - Every row in `08_` has `road_type = 'Single Lane Asphalt'` and `flood_prone_indicator = 'LOW'`, suppressing road-type and flood sensitivity in baseline scoring (unlike `02_` which distinguishes `Unpaved / Gravel Road`).
4. **Low Anganwadi Village Coverage (`06_`)**:
   - `480` records across `30,771` villages (**1.56%** coverage). The remaining `30,291` villages (**98.44%**) lack SAM/MAM telemetry and receive the conservative `50.0` nutrition baseline.
5. **Domain Logic Consistency**:
   - `0` cases of `children_screened > children_registered` (`06_`), `0` cases of `doctors_in_position > doctors_sanctioned` (`03_`), and `0` cases of `children_under_5 + elderly_population > population` (`02_`).
