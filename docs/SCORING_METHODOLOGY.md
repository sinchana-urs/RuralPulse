# 10-Dimensional Vulnerability Scoring Methodology & Validation

Implemented in `backend/app/services/scoring_engine.py` (`SCORING_VERSION = "2.0.0"`).

## 1. Dimensions, Weights, Directionality & Normalization

| Dimension | Weight | Input Metrics | Risk Direction | Missing Rule |
| :--- | :---: | :--- | :--- | :---: |
| `healthcare_access` | 20% | `travel_time_to_phc_minutes`, `distance_to_phc_km`, `road_type`, `flood_prone_indicator` | Higher distance/time/unpaved/flood = Higher risk | `50.0` if both time & dist missing |
| `maternal_child_health` | 15% | `anc_coverage`, `institutional_delivery` | Higher coverage % = Lower risk | `50.0` if both missing |
| `immunization_coverage` | 15% | `immunization_coverage` | Higher immunization % = Lower risk | `50.0` if missing |
| `nutrition_malnutrition` | 10% | `children_screened`, `sam_cases`, `mam_cases` | Higher SAM/MAM % = Higher risk | `50.0` if all missing |
| `infrastructure` | 10% | `road_access`, `drinking_water_access`, `telecom_connectivity`, `electricity_access` | Unpaved/no tap/poor 2G/no power = Higher risk | `50.0` if road, water, telecom all missing |
| `demographics` | 10% | `population`, `children_under_5`, `elderly_population`, `literacy_rate` | Higher <5 share, elderly share, lower literacy = Higher risk | `50.0` if population missing/<=0 |
| `operational_resources` | 5% | `doctors_sanctioned/in_position`, `nurses_sanctioned/in_position`, `medicine_stock_days` | Higher vacancy % / lower stock days = Higher risk | `50.0` if all missing |
| `weather_environmental` | 5% | `rainfall`, `heavy_rainfall_warning`, `temperature` | Higher rainfall / warning / `>=40°C` = Higher risk | `50.0` if rainfall & warning missing |
| `service_utilization` | 5% | Catchment PHC `opd` | Lower OPD volume (<2000) = Higher deficit score | `50.0` if missing |
| `historical_trend` | 5% | `historical_outbreak_score` or `disease_indicators` mean | Higher burden = Higher risk | `50.0` if unavailable |

## 2. Classification Thresholds & Why Baseline Production DB Has 0 Critical Villages
- Thresholds (`classify_risk_level`): `<30.0` **LOW**, `30.0–49.9` **MEDIUM**, `50.0–69.9` **HIGH**, `>=70.0` **CRITICAL**.
- **Root Cause Investigation (`0` Critical Villages in Baseline `karnataka_health.db`)**:
  Across all `30,771` baseline villages, observed scores span `20.2` to **`63.4`** (`1,447` HIGH, `26,280` MEDIUM, `3,044` LOW, `0` CRITICAL). This is mathematically expected from the baseline inputs without altering weights/thresholds:
  1. District-averaged NFHS-5 indicators (`05_`, combined **30% weight**) range `71.2%–90.3%` ANC and `75.0%–93.7%` immunization, bounding maternal/immunization subscores around `~25–68`.
  2. Missing village-level Poshan rows (**98.44%** of villages) and unmet facility FKs (`10,811` villages) contribute conservative `50.0` baselines (`0.50 × weight`) instead of `100.0`, pulling extremes toward the center.
  3. Baseline `08_` sets `flood_prone_indicator = 'LOW'` and `road_type = 'Single Lane Asphalt'` uniformly.
  4. When severe multi-dimensional deficits are genuinely present (verified by constructed synthetic test inputs in `tests/test_scoring.py::test_low_medium_high_and_critical_synthetic_scenarios`), the formula deterministically crosses `>= 70.0` into `CRITICAL`.
