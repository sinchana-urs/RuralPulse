# Synthetic Demonstration Dataset Guide (`data/demo/`)

Generated deterministically (`SEED = 2026`) by `etl/generate_demo_dataset.py`.

> **Strict Separation Notice**: All files in `data/demo/` carry `source = "SYNTHETIC_DEMO_RECORD (Non-Official Scenario Seed=2026)"`, use `DEMO-FAC-*` / `AWC-DEMO-*` IDs, and are **never** mixed into `data/datasets/` or represented as government data. No fabricated village coordinates are generated.

## Regenerating Cleanly
```bash
python etl/generate_demo_dataset.py
```

## Covered Demonstration Scenarios

| Scenario File | Real LGD Identifiers Reused | Scenario Demonstrated |
| :--- | :--- | :--- |
| `demo_village_accessibility.csv` | `598623` (Bagalkote), `939730` (Bengaluru Rural), `618842` (Mysuru) | High PHC travel barrier (52m / 19.5 km / flood YES) vs well-served (7m / 1.8 km) vs severe isolation (65m / 24 km / HIGH flood) |
| `demo_village_demographics.csv` | `598623`, `939730`, `618842`, `938736` (Chamarajanagar) | Unpaved roads / poor 2G / open well vs piped tap / 4G / paved vs **missing infrastructure amenities (`""`)** preserving conservative scoring |
| `demo_anganwadi_nutrition.csv` | `598625` (Bagalkote), `618842` (Mysuru), `939730` | Severe malnutrition burden (`AWC-DEMO-545-01`: 6 SAM + 12 MAM among 60 screened) vs healthy baseline (`0` SAM, `1` MAM) |
| `demo_health_facilities.csv` | `DEMO-FAC-545-01` (Mysuru), `DEMO-FAC-526-01` (Bengaluru Rural) | Severe staffing deficit (`0/3` doctors, `1/4` nurses) vs fully staffed baseline (`2/2` doctors, `4/4` nurses) |
| `demo_health_indicators.csv` | Districts `545` (Mysuru), `526` (Bengaluru Rural) | Poor maternal ANC (`54%`) & immunization (`58%`) vs high coverage (`94%` ANC, `96.5%` immunization) |
| `demo_weather_hazards.csv` | Districts `534` (Dakshina Kannada), `545` (Mysuru) | Heavy rainfall warning (`YES`/`HIGH`), `62–90 mm` rain, and heat alert (`41.2°C`) |
| `99_demo_validation_conflicts.csv` | `AWC-BAD-01..04` | Invalid LGD village FK (`999999999`), `screened > registered`, duplicate PK + negative `sam_cases`, non-integer type mismatch (`"not_an_int"`) |
