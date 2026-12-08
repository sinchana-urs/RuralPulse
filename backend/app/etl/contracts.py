"""Canonical dataset contracts, schemas, bounds, and domain rules for RuralPulse ETL."""

from typing import Any, Dict

# Authoritative Karnataka State latitude/longitude bounding box
KARNATAKA_LAT_BOUNDS = (11.5, 18.6)
KARNATAKA_LON_BOUNDS = (74.0, 78.6)

# Protected operational sentinel strings (must not be silently coerced to zero)
PROTECTED_SENTINEL_PHRASE = "not publicly available"

DATASET_CONTRACTS: Dict[str, Dict[str, Any]] = {
    "anganwadi_nutrition": {
        "label": "Anganwadi Nutrition (SAM/MAM)",
        "pk_col": "anganwadi_id",
        "requires_valid_village": True,
        "requires_valid_district": True,
        "required_columns": [
            "anganwadi_id",
            "anganwadi_name",
            "village_code",
            "district_code",
            "taluk_code",
            "children_screened",
            "sam_cases",
            "mam_cases",
        ],
        "types": {
            "anganwadi_id": "str",
            "anganwadi_name": "str",
            "village_code": "int",
            "district_code": "int",
            "taluk_code": "int",
            "children_registered": "int",
            "children_screened": "int",
            "sam_cases": "int",
            "mam_cases": "int",
        },
        "ranges": {
            "children_registered": (0, 2000),
            "children_screened": (0, 2000),
            "sam_cases": (0, 500),
            "mam_cases": (0, 500),
        },
        "cross_checks": ["screened_le_registered", "malnutrition_le_screened"],
    },
    "health_facilities": {
        "label": "Health Facility Master",
        "pk_col": "facility_id",
        "requires_valid_village": False,
        "requires_valid_district": True,
        "required_columns": [
            "facility_id",
            "facility_name",
            "facility_type",
            "district_code",
            "taluk_code",
        ],
        "types": {
            "facility_id": "str",
            "facility_name": "str",
            "facility_type": "str",
            "district_code": "int",
            "taluk_code": "int",
            "village_code": "int",
            "latitude": "float",
            "longitude": "float",
            "beds": "int",
            "doctors_sanctioned": "int",
            "doctors_in_position": "int",
            "nurses_sanctioned": "int",
            "nurses_in_position": "int",
        },
        "ranges": {
            "beds": (0, 2000),
            "doctors_sanctioned": (0, 200),
            "doctors_in_position": (0, 200),
            "nurses_sanctioned": (0, 500),
            "nurses_in_position": (0, 500),
        },
        "allowed_values": {
            "facility_type": {"PHC", "CHC", "SC", "SDH", "DH", "UPHC", "TALUK_HOSPITAL", "DEMO_PHC"},
        },
        "cross_checks": ["doctors_pos_le_sanctioned", "nurses_pos_le_sanctioned"],
    },
    "weather_hazards": {
        "label": "District Weather & Hazard Feed",
        "pk_col": "district_code",
        "requires_valid_village": False,
        "requires_valid_district": True,
        "required_columns": [
            "district_code",
            "district_name",
            "taluk_code",
            "taluk_name",
            "rainfall",
            "temperature",
            "heavy_rainfall_warning",
        ],
        "types": {
            "district_code": "int",
            "district_name": "str",
            "taluk_code": "int",
            "taluk_name": "str",
            "rainfall": "float",
            "temperature": "float",
            "humidity": "float",
            "heavy_rainfall_warning": "str",
        },
        "ranges": {
            "rainfall": (0.0, 1500.0),
            "temperature": (-5.0, 55.0),
            "humidity": (0.0, 100.0),
        },
        "allowed_values": {
            "heavy_rainfall_warning": {"YES", "NO", "HIGH", "LOW", "MODERATE", "RED", "ORANGE", "YELLOW", "NONE"},
        },
    },
    "village_demographics": {
        "label": "Village Demographics & Amenities",
        "pk_col": "village_code",
        "requires_valid_village": True,
        "requires_valid_district": False,
        "required_columns": [
            "village_code",
            "population",
            "children_under_5",
            "elderly_population",
            "literacy_rate",
        ],
        "types": {
            "village_code": "int",
            "population": "int",
            "children_under_5": "int",
            "elderly_population": "int",
            "literacy_rate": "float",
            "road_access": "str",
            "drinking_water_access": "str",
            "electricity_access": "str",
            "telecom_connectivity": "str",
        },
        "ranges": {
            "population": (1, 500000),
            "children_under_5": (0, 100000),
            "elderly_population": (0, 100000),
            "literacy_rate": (0.0, 100.0),
        },
        "cross_checks": ["subpopulations_le_population"],
    },
    "village_accessibility": {
        "label": "Village PHC/CHC Accessibility",
        "pk_col": "village_code",
        "requires_valid_village": True,
        "requires_valid_district": False,
        "required_columns": [
            "village_code",
            "distance_to_phc_km",
            "travel_time_to_phc_minutes",
        ],
        "types": {
            "village_code": "int",
            "nearest_phc_id": "str",
            "distance_to_phc_km": "float",
            "travel_time_to_phc_minutes": "float",
            "road_type": "str",
            "flood_prone_indicator": "str",
        },
        "ranges": {
            "distance_to_phc_km": (0.0, 250.0),
            "travel_time_to_phc_minutes": (0.0, 600.0),
        },
    },
    "health_indicators": {
        "label": "District Maternal & Immunization Indicators",
        "pk_col": "district_code",
        "requires_valid_village": False,
        "requires_valid_district": True,
        "required_columns": [
            "district_code",
            "immunization_coverage",
            "anc_coverage",
            "institutional_delivery",
        ],
        "types": {
            "district_code": "int",
            "immunization_coverage": "float",
            "anc_coverage": "float",
            "institutional_delivery": "float",
        },
        "ranges": {
            "immunization_coverage": (0.0, 100.0),
            "anc_coverage": (0.0, 100.0),
            "institutional_delivery": (0.0, 100.0),
        },
    },
}
