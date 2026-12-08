# RuralPulse Data Dictionary

This dictionary documents the canonical fields across the 11 datasets under `data/datasets/` and their relational mapping into the SQLAlchemy database (`backend/app/models/domain.py`).

## 1. `01_lgd_karnataka_administrative_master.csv` (`lgd_villages`)
- **Primary Key**: `village_code` (`int`) — LGD 6-digit village identifier (`597114–960182`).
- **Columns (16)**: `state_code` (`int`, `29`), `state_name` (`str`), `district_code` (`int`, 31 unique), `district_name` (`str`), `taluk_code` (`int`, 240 unique), `taluk_name` (`str`), `village_code` (`int` PK), `village_name` (`str`), `gram_panchayat_code` (`int`), `gram_panchayat_name` (`str`), `latitude` (`float`), `longitude` (`float`), `source` (`str`), `source_url` (`str`), `retrieval_date` (`str`), `record_status` (`str`).
- **DB Additions**: `coordinate_precision` (`LGD_MASTER_SOURCE` or `DISTRICT_BOUNDED_CENTROID_ESTIMATE`).

## 2. `02_karnataka_village_demographics_infrastructure.csv` (`village_demographics`)
- **Primary / Foreign Key**: `village_code` (`int` -> `lgd_villages.village_code`, 1:1 across 30,771 rows).
- **Columns (17)**: `village_code` (`int`), `population` (`int`), `male_population` (`int`), `female_population` (`int`), `children_under_5` (`int`), `elderly_population` (`int`), `households` (`int`), `literacy_rate` (`float`), `drinking_water_access` (`str`), `electricity_access` (`str`), `road_access` (`str`), `telecom_connectivity` (`str`), `internet_connectivity` (`str`), `source` (`str`), `source_year` (`int`), `geographic_granularity` (`str`), `source_url` (`str`).

## 3. `03_karnataka_health_facility_master.csv` (`health_facilities`)
- **Primary Key**: `facility_id` (`str`, e.g., `KA-CHC-10001`, `KA-PHC-10002`).
- **Columns (19)**: `facility_id`, `facility_name`, `facility_type` (`PHC`/`CHC`), `sub_centre_or_phc_or_chc`, `district_code` (`int`), `taluk_code` (`int`), `village_code` (`int`), `latitude` (`float`), `longitude` (`float`), `beds` (`int`), `doctors_sanctioned` (`int`), `doctors_in_position` (`int`), `nurses_sanctioned` (`int`), `nurses_in_position` (`int`), `anm_available` (`int`), `facility_status` (`str`), `source`, `source_date`, `source_url`.

## 4. `04_karnataka_health_service_utilization.csv` (`health_service_utilization`)
- **Foreign Key**: `facility_id` (`str` -> `health_facilities.facility_id`, 1:1 across 720 facilities).
- **Columns (19)**: `facility_id`, `village_code`, `district_code`, `taluk_code`, `reporting_period`, `opd`, `ipd`, `anc_visits`, `pnc_visits`, `institutional_deliveries`, `immunization_sessions`, `children_immunized`, `high_risk_pregnancies`, `referrals`, `outreach_sessions`, `source`, `source_date`, `source_url`, `geographic_granularity`.

## 5. `05_karnataka_health_indicators.csv` (`health_indicators`)
- **Key**: `district_code` (`int`, 31 districts).
- **Columns (16)**: `geographic_level`, `geographic_code`, `geographic_name`, `district_code`, `reporting_period`, `immunization_coverage` (`float` %), `anc_coverage` (`float` %), `institutional_delivery` (`float` %), `maternal_health_indicators` (JSON text), `child_health_indicators` (JSON text), `nutrition_indicators` (JSON text), `mortality_indicators` (JSON text), `disease_indicators` (JSON text), `source`, `source_year`, `source_url`.

## 6. `06_karnataka_anganwadi_nutrition.csv` (`anganwadi_nutrition`)
- **Primary Key**: `anganwadi_id` (`str`); **Foreign Keys**: `village_code`, `district_code`, `taluk_code`.
- **Columns (21)**: `anganwadi_id`, `anganwadi_name`, `village_code`, `district_code`, `taluk_code`, `children_registered`, `children_screened`, `sam_cases`, `mam_cases`, `malnutrition_cases`, `nutrition_services`, `medicine_availability`, `drinking_water`, `toilet_availability`, `worker_available`, `helper_available`, `doctor_visit`, `last_inspection_date`, `source`, `source_date`, `source_url`.

## 7. `07_karnataka_weather_hazard_realtime.csv` (`weather_hazards`)
- **Key**: `district_code` (`int`, 31 districts).
- **Columns (19)**: `timestamp`, `district_code`, `district_name`, `taluk_code`, `taluk_name`, `weather_station_id`, `latitude`, `longitude`, `rainfall`, `temperature`, `humidity`, `wind_speed`, `weather_warning`, `heavy_rainfall_warning`, `forecast_rainfall`, `forecast_date`, `source`, `source_url`, `retrieval_timestamp`.

## 8. `08_karnataka_village_health_accessibility.csv` (`village_accessibility`)
- **Primary / Foreign Key**: `village_code` (`int` -> `lgd_villages.village_code`, 30,771 rows).
- **Columns (15)**: `village_code`, `nearest_phc_id`, `nearest_chc_id`, `distance_to_phc_km`, `travel_time_to_phc_minutes`, `distance_to_chc_km`, `travel_time_to_chc_minutes`, `road_type`, `road_accessibility`, `flood_prone_indicator`, `elevation`, `river_crossing_risk`, `source`, `calculation_method`, `calculation_date`.

## 9. `09_karnataka_health_operational_resources.csv` (`operational_resources`)
- **Key**: `facility_id` (`str`, 20 rows). Operational drug stock fields hold protected-access sentinels (`"Not publicly available / Authorized government access required"`).
- **Columns (15)**: `facility_id`, `village_code`, `timestamp`, `vaccine_name`, `vaccine_stock`, `vaccine_stock_days`, `ifa_stock`, `ifa_stock_days`, `essential_medicine_stock`, `medicine_stock_days`, `doctor_available`, `nurse_available`, `anm_available`, `source`, `data_status`.

## 10. `10_karnataka_mmu_operations.csv` (`mmu_operations`)
- **Primary Key**: `mmu_id` (`str`, 10 rows). Real-time GPS & patient telemetry fields hold protected-access sentinels.
- **Columns (16)**: `mmu_id`, `mmu_name`, `district_code`, `taluk_code`, `current_latitude`, `current_longitude`, `timestamp`, `status`, `vehicle_status`, `assigned_area`, `current_mission`, `available_from`, `patients_served`, `last_service_date`, `source`, `data_status`.

## 11. `11_karnataka_health_data_availability_matrix.csv` (`data_availability_matrix`)
- **Primary Key**: `dataset` (`str`, 10 governance entries).
- **Columns (17)**: `dataset`, `field`, `source_organization`, `source_name`, `source_url`, `geographic_granularity`, `temporal_granularity`, `update_frequency`, `historical_coverage`, `real_time_available`, `publicly_accessible`, `api_available`, `download_available`, `license`, `data_quality_notes`, `missingness`, `access_requirements`.
