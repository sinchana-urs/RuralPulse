"""
Deterministic Synthetic Demonstration Dataset Generator (Seed = 2026).

Outputs cleanly into data/demo/ ONLY — never modifies or mixes with official baseline
files in data/datasets/. Uses legitimate Karnataka LGD village/taluk/district codes
with safe `DEMO-` / `AWC-DEMO-` identifiers and explicit `SYNTHETIC_DEMO_RECORD` tags.
"""

import argparse
import csv
import json
import random
from pathlib import Path

RANDOM_SEED = 2026
SOURCE_TAG = "SYNTHETIC_DEMO_RECORD (Non-Official Scenario Seed=2026)"

DEMO_VILLAGES = [
    # (village_code, village_name, district_code, district_name, taluk_code, taluk_name, scenario)
    (598623, "Hanamaneri Inam", 524, "Bagalkote", 5446, "Badami", "HIGH_ACCESS_AND_INFRA_BARRIER"),
    (598625, "Karadigudd S.A", 524, "Bagalkote", 5446, "Badami", "HIGH_NUTRITION_SAM_MAM_CONCERN"),
    (617547, "Devasyapadur", 534, "Dakshina Kannada", 5562, "Bantval", "MEDIUM_VULNERABILITY_BASELINE"),
    (939730, "Kasaba Devanahalli", 526, "Bengaluru Rural", 5603, "Devanahalli", "LOW_VULNERABILITY_WELL_SERVED"),
    (618842, "Yelehundikaval", 545, "Mysuru", 5573, "Heggadadevankote", "CRITICAL_MULTI_DIMENSIONAL_AND_STAFF_SHORTAGE"),
    (619602, "Navilur", 531, "Chamarajanagar", 5577, "Chamarajanagar", "MISSING_SURVEY_DATA_CONSERVATIVE_BASELINE"),
]


def _write_csv(path: Path, headers: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)


def generate_demo_suite(out_dir: Path, seed: int = RANDOM_SEED) -> dict:
    rng = random.Random(seed)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Demo Health Facilities (Operational Resource Deficits vs Adequate Staffing)
    fac_headers = [
        "facility_id", "facility_name", "facility_type", "district_code", "taluk_code",
        "village_code", "beds", "doctors_sanctioned", "doctors_in_position",
        "nurses_sanctioned", "nurses_in_position", "facility_status", "source",
    ]
    fac_rows = [
        {
            "facility_id": "DEMO-FAC-545-01",
            "facility_name": "DEMO PHC Heggadadevankote Severe Vacancy",
            "facility_type": "DEMO_PHC",
            "district_code": 545,
            "taluk_code": 5573,
            "village_code": 618842,
            "beds": 6,
            "doctors_sanctioned": 3,
            "doctors_in_position": 0,
            "nurses_sanctioned": 4,
            "nurses_in_position": 1,
            "facility_status": "UNDERSTAFFED_DEMO",
            "source": SOURCE_TAG,
        },
        {
            "facility_id": "DEMO-FAC-526-01",
            "facility_name": "DEMO PHC Devanahalli Well-Staffed",
            "facility_type": "DEMO_PHC",
            "district_code": 526,
            "taluk_code": 5603,
            "village_code": 939730,
            "beds": 12,
            "doctors_sanctioned": 2,
            "doctors_in_position": 2,
            "nurses_sanctioned": 4,
            "nurses_in_position": 4,
            "facility_status": "FUNCTIONAL",
            "source": SOURCE_TAG,
        },
    ]
    _write_csv(out_dir / "demo_health_facilities.csv", fac_headers, fac_rows)

    # 2. Demo Demographics & Infrastructure Scenarios
    demo_headers = [
        "village_code", "population", "children_under_5", "elderly_population", "literacy_rate",
        "road_access", "drinking_water_access", "electricity_access", "telecom_connectivity", "source",
    ]
    demo_rows = [
        {
            "village_code": 598623, "population": 2400, "children_under_5": 310, "elderly_population": 290,
            "literacy_rate": 54.0, "road_access": "Unpaved Kutcha Road", "drinking_water_access": "Open Well",
            "electricity_access": "Limited Hours", "telecom_connectivity": "Poor 2G", "source": SOURCE_TAG,
        },
        {
            "village_code": 939730, "population": 3200, "children_under_5": 190, "elderly_population": 210,
            "literacy_rate": 91.5, "road_access": "Paved All-Weather Road", "drinking_water_access": "Piped Tap Water",
            "electricity_access": "Reliable 24h", "telecom_connectivity": "4G Good", "source": SOURCE_TAG,
        },
        {
            "village_code": 618842, "population": 1950, "children_under_5": 280, "elderly_population": 260,
            "literacy_rate": 51.0, "road_access": "Unpaved Gravel Road", "drinking_water_access": "Seasonal Stream",
            "electricity_access": "No Grid Backup", "telecom_connectivity": "No Signal", "source": SOURCE_TAG,
        },
        {
            # MEDIUM scenario (moderate access, moderate infrastructure, 0 SAM / 2 MAM)
            "village_code": 617547, "population": 1850, "children_under_5": 155, "elderly_population": 165,
            "literacy_rate": 76.0, "road_access": "Major District Road", "drinking_water_access": "Piped Tap Water",
            "electricity_access": "Grid", "telecom_connectivity": "Poor 2G", "source": SOURCE_TAG,
        },
        {
            # Missing infrastructure amenities explicitly left blank (preserved as missing, never silent zero)
            "village_code": 619602, "population": 1450, "children_under_5": 140, "elderly_population": 130,
            "literacy_rate": 68.5, "road_access": "", "drinking_water_access": "",
            "electricity_access": "", "telecom_connectivity": "", "source": SOURCE_TAG,
        },
    ]
    _write_csv(out_dir / "demo_village_demographics.csv", demo_headers, demo_rows)

    # 3. Demo Healthcare Accessibility Scenarios
    acc_headers = [
        "village_code", "nearest_phc_id", "distance_to_phc_km", "travel_time_to_phc_minutes",
        "road_type", "flood_prone_indicator", "source",
    ]
    acc_rows = [
        {
            "village_code": 598623, "nearest_phc_id": "KA-PHC-10011",
            "distance_to_phc_km": 19.5, "travel_time_to_phc_minutes": 52,
            "road_type": "UNPAVED GRAVEL", "flood_prone_indicator": "YES", "source": SOURCE_TAG,
        },
        {
            "village_code": 939730, "nearest_phc_id": "DEMO-FAC-526-01",
            "distance_to_phc_km": 1.8, "travel_time_to_phc_minutes": 7,
            "road_type": "Paved Asphalt", "flood_prone_indicator": "LOW", "source": SOURCE_TAG,
        },
        {
            "village_code": 618842, "nearest_phc_id": "DEMO-FAC-545-01",
            "distance_to_phc_km": 24.0, "travel_time_to_phc_minutes": 65,
            "road_type": "KUTCHA TRACK", "flood_prone_indicator": "HIGH", "source": SOURCE_TAG,
        },
        {
            "village_code": 617547, "nearest_phc_id": "KA-PHC-10101",
            "distance_to_phc_km": 8.0, "travel_time_to_phc_minutes": 26,
            "road_type": "Single Lane Asphalt", "flood_prone_indicator": "LOW", "source": SOURCE_TAG,
        },
    ]
    _write_csv(out_dir / "demo_village_accessibility.csv", acc_headers, acc_rows)

    # 4. Demo Anganwadi Nutrition Scenarios
    ang_headers = [
        "anganwadi_id", "anganwadi_name", "village_code", "district_code", "taluk_code",
        "children_registered", "children_screened", "sam_cases", "mam_cases", "source",
    ]
    ang_rows = [
        {
            "anganwadi_id": "AWC-DEMO-524-01", "anganwadi_name": "DEMO Karadigudd High-Risk Nutrition Centre",
            "village_code": 598625, "district_code": 524, "taluk_code": 5446,
            "children_registered": 75, "children_screened": 70, "sam_cases": 5, "mam_cases": 11, "source": SOURCE_TAG,
        },
        {
            "anganwadi_id": "AWC-DEMO-545-01", "anganwadi_name": "DEMO Yelehundikaval Severe SAM Centre",
            "village_code": 618842, "district_code": 545, "taluk_code": 5573,
            "children_registered": 65, "children_screened": 60, "sam_cases": 6, "mam_cases": 12, "source": SOURCE_TAG,
        },
        {
            "anganwadi_id": "AWC-DEMO-526-01", "anganwadi_name": "DEMO Devanahalli Healthy Baseline Centre",
            "village_code": 939730, "district_code": 526, "taluk_code": 5603,
            "children_registered": 80, "children_screened": 78, "sam_cases": 0, "mam_cases": 1, "source": SOURCE_TAG,
        },
        {
            "anganwadi_id": "AWC-DEMO-534-01", "anganwadi_name": "DEMO Devasyapadur Moderate Baseline Centre",
            "village_code": 617547, "district_code": 534, "taluk_code": 5562,
            "children_registered": 70, "children_screened": 65, "sam_cases": 0, "mam_cases": 2, "source": SOURCE_TAG,
        },
    ]
    _write_csv(out_dir / "demo_anganwadi_nutrition.csv", ang_headers, ang_rows)

    # 5. Demo Maternal & Immunization Scenarios
    ind_headers = [
        "district_code", "immunization_coverage", "anc_coverage", "institutional_delivery", "source",
    ]
    ind_rows = [
        {"district_code": 545, "immunization_coverage": 58.0, "anc_coverage": 54.0, "institutional_delivery": 72.0, "source": SOURCE_TAG},
        {"district_code": 526, "immunization_coverage": 96.5, "anc_coverage": 94.0, "institutional_delivery": 99.0, "source": SOURCE_TAG},
    ]
    _write_csv(out_dir / "demo_health_indicators.csv", ind_headers, ind_rows)

    # 6. Demo Environmental / Weather Hazard Scenarios
    wx_headers = [
        "district_code", "district_name", "taluk_code", "taluk_name",
        "rainfall", "temperature", "humidity", "heavy_rainfall_warning", "source",
    ]
    wx_rows = [
        {
            "district_code": 534, "district_name": "Dakshina Kannada", "taluk_code": 5562, "taluk_name": "Bantval",
            "rainfall": round(78.0 + rng.uniform(0, 12), 1), "temperature": 29.5, "humidity": 94.0,
            "heavy_rainfall_warning": "YES", "source": SOURCE_TAG,
        },
        {
            "district_code": 545, "district_name": "Mysuru", "taluk_code": 5573, "taluk_name": "Heggadadevankote",
            "rainfall": 62.0, "temperature": 41.2, "humidity": 82.0,
            "heavy_rainfall_warning": "HIGH", "source": SOURCE_TAG,
        },
    ]
    _write_csv(out_dir / "demo_weather_hazards.csv", wx_headers, wx_rows)

    # 7. Intentionally Invalid / Conflicting CSV (For Automated Validation Rejection Testing)
    bad_headers = [
        "anganwadi_id", "anganwadi_name", "village_code", "district_code", "taluk_code",
        "children_registered", "children_screened", "sam_cases", "mam_cases", "source",
    ]
    bad_rows = [
        {   # Invalid LGD village_code
            "anganwadi_id": "AWC-BAD-01", "anganwadi_name": "Invalid Village FK Row",
            "village_code": 999999999, "district_code": 524, "taluk_code": 5446,
            "children_registered": 50, "children_screened": 45, "sam_cases": 1, "mam_cases": 2, "source": SOURCE_TAG,
        },
        {   # Logical inconsistency: screened > registered & sam+mam > screened
            "anganwadi_id": "AWC-BAD-02", "anganwadi_name": "Screened Exceeds Registered Row",
            "village_code": 598623, "district_code": 524, "taluk_code": 5446,
            "children_registered": 30, "children_screened": 45, "sam_cases": 25, "mam_cases": 25, "source": SOURCE_TAG,
        },
        {   # Negative integer & duplicate ID test
            "anganwadi_id": "AWC-BAD-02", "anganwadi_name": "Negative Range & Duplicate PK",
            "village_code": 598623, "district_code": 524, "taluk_code": 5446,
            "children_registered": 50, "children_screened": 40, "sam_cases": -3, "mam_cases": 2, "source": SOURCE_TAG,
        },
        {   # Type mismatch
            "anganwadi_id": "AWC-BAD-04", "anganwadi_name": "Type Mismatch Row",
            "village_code": 598623, "district_code": 524, "taluk_code": 5446,
            "children_registered": 50, "children_screened": "not_an_int", "sam_cases": 1, "mam_cases": 1, "source": SOURCE_TAG,
        },
    ]
    _write_csv(out_dir / "99_demo_validation_conflicts.csv", bad_headers, bad_rows)

    manifest = {
        "seed": seed,
        "provenance_classification": "SYNTHETIC_DEMO_DATA",
        "disclaimer": "Strictly synthetic interview/evaluation scenarios. Never cite as official government statistics.",
        "scenarios_covered": [
            "High healthcare vulnerability (travel time, flood barrier, distance)",
            "Low healthcare vulnerability (urban-fringe well-served baseline)",
            "Poor maternal & child health indicators (54% ANC, 72% institutional delivery)",
            "Low immunization coverage (58% coverage deficit)",
            "Nutrition-related concerns (6 SAM & 12 MAM cases among 60 screened)",
            "Infrastructure limitations (unpaved road, poor 2G/no signal, open well/stream)",
            "Inadequate operational resources (0/3 doctors, 1/4 nurses in DEMO-FAC-545-01)",
            "Environmental hazards (heavy rainfall warning YES / HIGH, heat >= 40C)",
            "Missing survey data (blank amenities preserving missing indicators cleanly)",
            "Conflicting/invalid validation rows (99_demo_validation_conflicts.csv)",
        ],
        "files": sorted([p.name for p in out_dir.glob("*.csv")]),
    }
    (out_dir / "demo_scenario_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate isolated synthetic RuralPulse demonstration datasets.")
    parser.add_argument("--out-dir", default="data/demo", help="Target folder relative to repository root")
    parser.add_argument("--seed", type=int, default=RANDOM_SEED)
    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parent.parent
    result = generate_demo_suite(repo_root / args.out_dir, seed=args.seed)
    print(json.dumps(result, indent=2))
