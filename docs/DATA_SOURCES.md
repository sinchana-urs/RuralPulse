# Data Sources & Provenance Audit

| Dataset | Rows | Classification | Attribution & Runtime Usage |
| :--- | :---: | :--- | :--- |
| `01_lgd_karnataka_administrative_master.csv` | 30,771 | **Authoritative Hierarchy / Derived Coords** | MoPR LGD 2026 codes (`district_code`, `taluk_code`, `village_code`). Runtime `lgd_villages` master; `30,373` coordinates realigned to district-bounded estimates (`398` retained `LGD_MASTER_SOURCE`). |
| `02_karnataka_village_demographics_infrastructure.csv` | 30,771 | **ETL-Modeled Baseline (from Census/DCHB priors)** | Feeds `village_demographics` & scoring (`demographics`, `infrastructure`). Generated offline by `etl/build_karnataka_healthcare_data_foundation.py`. |
| `03_karnataka_health_facility_master.csv` | 720 | **Semi-Authoritative Baseline (NIN/RHS priors)** | Feeds `health_facilities` (240 CHCs, 480 PHCs across 240 taluks) & facility staffing checks. |
| `04_karnataka_health_service_utilization.csv` | 720 | **Baseline Utilization (HMIS priors)** | Feeds `health_service_utilization`; used in scoring dimension `service_utilization`. Live HMIS API is **not connected**. |
| `05_karnataka_health_indicators.csv` | 31 | **Baseline District Survey (NFHS-5 priors)** | Feeds `health_indicators` (`anc_coverage`, `institutional_delivery`, `immunization_coverage`, `disease_indicators`). |
| `06_karnataka_anganwadi_nutrition.csv` | 480 | **Sample Sub-District Coverage (Poshan priors)** | Feeds `anganwadi_nutrition` & `/api/v1/nutrition/summary`. Covers 480/30,771 villages (1.56%). Live Poshan API is **not connected**. |
| `07_karnataka_weather_hazard_realtime.csv` | 31 | **Seed Baseline (Overwritten by Open-Meteo Proxy)** | Feeds `weather_hazards`. Official IMD/KSNDMC feed is **not connected**; `weather_sync.py` optionally fetches public Open-Meteo telemetry. |
| `08_karnataka_village_health_accessibility.csv` | 30,771 | **Derived Computational Layer** | Haversine distance/travel times feeding `village_accessibility` (`healthcare_access` dimension). |
| `09_karnataka_health_operational_resources.csv` | 20 | **Protected Placeholder Registry** | Displays `"Not publicly available / Authorized government access required"` in `/resources`. DVDMS API is **not connected**. |
| `10_karnataka_mmu_operations.csv` | 10 | **Fleet Registry + Protected GPS Placeholders** | Seeds MMU vehicle roster (`KA-MMU-*`); live 108 GPS telemetry is **not connected**. |
| `11_karnataka_health_data_availability_matrix.csv` | 10 | **Governance Metadata** | Powers `/api/v1/data-sources` and Data Provenance Reports. |

### Archive / Superseded Assets
- Files moved to `data/legacy_samples/` (`karnataka_layer*.csv`, `01_layer1_*.csv`) are unused intermediate ETL prototypes from earlier iterations and are **not** read by the application runtime.
- `data/demo/` contains explicitly tagged `SYNTHETIC_DEMO_RECORD` scenarios for isolated validation and demonstration tests only.
