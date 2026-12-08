# Geographic Anomaly & PHC Matching Investigation Report

*(Read-only investigation conducted against `data/datasets/` and `data/raw/raw_lgd_karnataka_2026.csv` — zero original CSV files modified.)*

---

## Part A: Investigation of 4,764 Out-of-Bounds Coordinates (`01_lgd_karnataka_administrative_master.csv`)

### 1. Root Cause & Upstream Comparison
- Inspection of [data/raw/raw_lgd_karnataka_2026.csv](file:///C:/Users/Sinchana%20T%20Urs/OneDrive/Desktop/IBMHp/RuralPulse/data/raw/raw_lgd_karnataka_2026.csv) confirms the authoritative Local Government Directory export contains **8 administrative columns only** (`state_code`, `state_name`, `district_code`, `district_name`, `sub-district_code`, `sub-district_name`, `village_code`, `village_name`) and **no latitude or longitude columns**.
- Coordinates in `01_lgd_karnataka_administrative_master.csv` were synthetically calculated by [etl/build_karnataka_healthcare_data_foundation.py](file:///C:/Users/Sinchana%20T%20Urs/OneDrive/Desktop/IBMHp/RuralPulse/etl/build_karnataka_healthcare_data_foundation.py#L49-L55) via an additive modulo grid (`lat_base + (sub-district_code % 100) * 0.02 + (village_code % 100) * 0.002`).

### 2. Categorized Anomaly Breakdown (`30,771` Rows Inspected)

| Anomaly Category | Count | Details & Districts Affected |
| :--- | :---: | :--- |
| **Latitude Overflow North of Karnataka (`lat > 18.6°N`)** | **1,763** | `lat_base = 17.1` pushed North Karnataka villages up to `19.218°N` (outside state border into Maharashtra/Telangana): **Kalaburagi (`938`), Yadgir (`527`), Vijayapura (`189`), Bidar (`109`)**. |
| **Longitude Overflow East of Karnataka (`lon > 78.6°E`)** | **3,001** | `lon_base = 78.0` pushed East Karnataka villages up to `79.758°E` (into Andhra Pradesh): **Kolar (`1,825`), Chikkaballapura (`1,176`)**. |
| **Total Out-of-State-Bounds Records** | **4,764** | Matches `1,763 + 3,001 = 4,764` (`15.48%` of `30,771`). |
| **Swapped Lat/Lon / Nulls / Zeros (`lat > 50` or `lon < 50`)** | **0** | Coordinate order (`latitude` in `[12.26, 19.22]`, `longitude` in `[74.66, 79.76]`) is consistent (not swapped). |
| **Inside State Box Yet Outside Assigned District Box** | **25,609** | In runtime SQLite (`lgd_villages`), **`30,373` / `30,771` (`98.71%`)** required district-bounded alignment (`DISTRICT_BOUNDED_CENTROID_ESTIMATE`), leaving `398` (`1.29%`) marked `LGD_MASTER_SOURCE`. |

### 3. Policy Applied
- Original `01_` CSV coordinates are preserved untouched.
- Runtime UI and API surface explicit coordinate provenance (`coordinate_precision`), and [MapComponent.tsx](file:///C:/Users/Sinchana%20T%20Urs/OneDrive/Desktop/IBMHp/RuralPulse/frontend/src/components/map/MapComponent.tsx) visually separates estimated centroids with dashed rings and explicit `"District-Bounded Estimate (Not Exact Village Coord)"` warnings until Survey of India / KGIS BHUVAN polygons are integrated.

---

## Part B: Investigation of 10,811 Unmatched `nearest_phc_id` References (`08_` vs `03_`)

### 1. Original Matching Logic & Root Cause
- `03_karnataka_health_facility_master.csv` (`etl/build_karnataka_healthcare_data_foundation.py` L143–188) builds `720` facilities sequentially across `240` taluks (`1 CHC + 2 PHCs` per taluk), numbered `10001..10720`.
- `08_karnataka_village_health_accessibility.csv` (L384) generated `nearest_phc_id` independently via `"KA-PHC-" + str(10000 + (sub-district_code % 200))` without querying `03_`.

### 2. Audit Classification (`30,771` Rows in `08_`)

| Relationship to `03_karnataka_health_facility_master.csv` | Count | % | Root Cause Explanation |
| :--- | :---: | :---: | :--- |
| **Modulo Collided With `KA-CHC-*` Slot** | **10,429** | 33.89% | Numeric ID `10001..10199` belonged to a `KA-CHC-*` row in `03_`, so `KA-PHC-{num}` does not exist. |
| **Modulo Landed on `KA-PHC-10000`** | **382** | 1.24% | `sub-district_code % 200 == 0` produced `KA-PHC-10000`, below `10001` start index. |
| *Subtotal: Unmatched Facility IDs* | **10,811** | **35.13%** | Missing from `03_` facility master. |
| **ID Existed in `03_` — Same Taluk** | **0** | 0.00% | Zero villages actually matched their true taluk via modulo! |
| **ID Existed in `03_` — Same District, Different Taluk** | **71** | 0.23% | Coincidental modulo collision within same district. |
| **ID Existed in `03_` — Wrong District Completely** | **19,889** | 64.64% | Coincidental modulo collision into an unrelated district's facility ID! |

### 3. Defensible Deterministic Matching Strategy (`backend/app/services/phc_matcher.py`)
Instead of assigning random PHCs or silently joining mismatched district IDs:
1. **`DIRECT_VERIFIED_TALUK_MATCH` (`HIGH` confidence)**: `nearest_phc_id` exists in `health_facilities` AND `facility.taluk_code == village.taluk_code`.
2. **`SAME_DISTRICT_CROSS_TALUK_MATCH` (`MEDIUM_LOW` confidence)**: `nearest_phc_id` exists AND `facility.district_code == village.district_code`.
3. **`TALUK_PRIMARY_PHC_DETERMINISTIC` (`MODERATE_TALUK_MATCH` confidence)**: If `nearest_phc_id` is absent OR violates `village.district_code`, resolve deterministically to the first `PHC` (lowest sorted `facility_id`) in `village.taluk_code` (every Karnataka taluk in `03_` has 2 registered PHCs — recovering `10,811 / 10,811` unmatched rows cleanly without randomness!).
4. **`DISTRICT_PHC_FALLBACK` (`LOW` confidence) / `UNMATCHED` (`NONE`)**: Only if a taluk has zero PHCs in `health_facilities`.
