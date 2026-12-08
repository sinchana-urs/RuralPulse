from app.services.scoring_engine import (
    DIMENSION_WEIGHTS,
    MISSING_DATA_CONSERVATIVE_SCORE,
    VulnerabilityScoringEngine,
    classify_risk_level,
)


def test_dimension_weights_sum_to_one():
    total_weight = round(sum(DIMENSION_WEIGHTS.values()), 6)
    assert total_weight == 1.0
    assert DIMENSION_WEIGHTS["healthcare_access"] == 0.20
    assert DIMENSION_WEIGHTS["maternal_child_health"] == 0.15
    assert DIMENSION_WEIGHTS["immunization_coverage"] == 0.15
    assert DIMENSION_WEIGHTS["nutrition_malnutrition"] == 0.10
    assert DIMENSION_WEIGHTS["infrastructure"] == 0.10
    assert DIMENSION_WEIGHTS["demographics"] == 0.10
    assert DIMENSION_WEIGHTS["operational_resources"] == 0.05
    assert DIMENSION_WEIGHTS["weather_environmental"] == 0.05
    assert DIMENSION_WEIGHTS["service_utilization"] == 0.05
    assert DIMENSION_WEIGHTS["historical_trend"] == 0.05


def test_risk_category_boundaries():
    assert classify_risk_level(0.0) == "LOW"
    assert classify_risk_level(29.9) == "LOW"
    assert classify_risk_level(30.0) == "MEDIUM"
    assert classify_risk_level(49.9) == "MEDIUM"
    assert classify_risk_level(50.0) == "HIGH"
    assert classify_risk_level(69.9) == "HIGH"
    assert classify_risk_level(70.0) == "CRITICAL"
    assert classify_risk_level(100.0) == "CRITICAL"


def test_missing_data_is_not_silently_zero_risk():
    res = VulnerabilityScoringEngine.compute_village_vulnerability_detailed()
    assert res["score"] == MISSING_DATA_CONSERVATIVE_SCORE
    assert res["risk_level"] == "HIGH"
    assert res["data_completeness_pct"] == 0.0
    assert len(res["missing_dimensions"]) == 10

    # Partial completeness: 5 populated dimensions, 5 missing -> 50.0%
    partial = VulnerabilityScoringEngine.compute_village_vulnerability_detailed(
        demographics={"population": 1000, "road_access": "Paved"},
        accessibility={"distance_to_phc_km": 4.0, "travel_time_to_phc_minutes": 15.0},
        district_indicators={"anc_coverage": 85.0, "institutional_delivery": 95.0, "immunization_coverage": 90.0},
    )
    assert partial["data_completeness_pct"] == 50.0
    assert len(partial["missing_dimensions"]) == 5


def test_low_medium_high_and_critical_synthetic_scenarios():
    # 1. LOW Scenario
    low_res = VulnerabilityScoringEngine.compute_village_vulnerability_detailed(
        demographics={
            "population": 3200, "children_under_5": 160, "elderly_population": 180, "literacy_rate": 92.0,
            "road_access": "Paved All-Weather", "drinking_water_access": "Piped Tap Water",
            "electricity_access": "Reliable 24h", "telecom_connectivity": "4G Good",
        },
        accessibility={"distance_to_phc_km": 1.8, "travel_time_to_phc_minutes": 7.0, "road_type": "Asphalt", "flood_prone_indicator": "LOW"},
        district_indicators={"anc_coverage": 95.0, "institutional_delivery": 99.0, "immunization_coverage": 97.0},
        anganwadi={"children_screened": 80, "sam_cases": 0, "mam_cases": 0},
        weather={"rainfall": 2.0, "heavy_rainfall_warning": "NO", "temperature": 27.0},
        facility_utilization={"opd": 2100},
        facility_resources={"doctors_sanctioned": 2, "doctors_in_position": 2, "nurses_sanctioned": 4, "nurses_in_position": 4, "medicine_stock_days": 28},
        historical_data={"historical_outbreak_score": 10.0},
    )
    assert low_res["risk_level"] == "LOW"
    assert low_res["score"] < 30.0
    assert low_res["data_completeness_pct"] == 100.0

    # 2. MEDIUM Scenario
    med_res = VulnerabilityScoringEngine.compute_village_vulnerability_detailed(
        demographics={
            "population": 1800, "children_under_5": 160, "elderly_population": 160, "literacy_rate": 72.0,
            "road_access": "Major District Road", "drinking_water_access": "Piped Tap Water",
            "electricity_access": "Grid", "telecom_connectivity": "4G",
        },
        accessibility={"distance_to_phc_km": 8.0, "travel_time_to_phc_minutes": 25.0, "road_type": "Asphalt", "flood_prone_indicator": "LOW"},
        district_indicators={"anc_coverage": 80.0, "institutional_delivery": 90.0, "immunization_coverage": 82.0},
        anganwadi={"children_screened": 60, "sam_cases": 0, "mam_cases": 3},
        weather={"rainfall": 10.0, "heavy_rainfall_warning": "NO", "temperature": 30.0},
        facility_utilization={"opd": 1200},
        facility_resources={"doctors_sanctioned": 2, "doctors_in_position": 1, "nurses_sanctioned": 4, "nurses_in_position": 3, "medicine_stock_days": 20},
        historical_data={"historical_outbreak_score": 25.0},
    )
    assert med_res["risk_level"] == "MEDIUM"
    assert 30.0 <= med_res["score"] < 50.0

    # 3. HIGH Scenario (50.0 - 69.9)
    high_res = VulnerabilityScoringEngine.compute_village_vulnerability_detailed(
        demographics={
            "population": 2400, "children_under_5": 240, "elderly_population": 220, "literacy_rate": 64.0,
            "road_access": "Major District Road", "drinking_water_access": "Borewell",
            "electricity_access": "Grid", "telecom_connectivity": "Poor 2G",
        },
        accessibility={"distance_to_phc_km": 12.0, "travel_time_to_phc_minutes": 36.0, "road_type": "UNPAVED", "flood_prone_indicator": "LOW"},
        district_indicators={"anc_coverage": 78.0, "institutional_delivery": 88.0, "immunization_coverage": 79.0},
        anganwadi={"children_screened": 60, "sam_cases": 1, "mam_cases": 3},
        weather={"rainfall": 15.0, "heavy_rainfall_warning": "NO", "temperature": 31.0},
        facility_utilization={"opd": 950},
        facility_resources={"doctors_sanctioned": 2, "doctors_in_position": 1, "nurses_sanctioned": 4, "nurses_in_position": 2, "medicine_stock_days": 15},
        historical_data={"historical_outbreak_score": 40.0},
    )
    assert high_res["risk_level"] == "HIGH"
    assert 50.0 <= high_res["score"] < 70.0

    # 4. CRITICAL Scenario (>= 70.0 requires multi-dimensional severe deficits simultaneously)
    crit_res = VulnerabilityScoringEngine.compute_village_vulnerability_detailed(
        demographics={
            "population": 1950, "children_under_5": 280, "elderly_population": 260, "literacy_rate": 51.0,
            "road_access": "Unpaved Gravel Road", "drinking_water_access": "Seasonal Stream",
            "electricity_access": "No Grid Backup", "telecom_connectivity": "No Signal",
        },
        accessibility={"distance_to_phc_km": 24.0, "travel_time_to_phc_minutes": 65.0, "road_type": "KUTCHA TRACK", "flood_prone_indicator": "HIGH"},
        district_indicators={"anc_coverage": 54.0, "institutional_delivery": 72.0, "immunization_coverage": 58.0},
        anganwadi={"children_screened": 60, "sam_cases": 6, "mam_cases": 12},
        weather={"rainfall": 62.0, "heavy_rainfall_warning": "HIGH", "temperature": 41.2},
        facility_utilization={"opd": 200},
        facility_resources={"doctors_sanctioned": 3, "doctors_in_position": 0, "nurses_sanctioned": 4, "nurses_in_position": 1, "medicine_stock_days": 2},
        historical_data={"historical_outbreak_score": 85.0},
    )
    assert crit_res["risk_level"] == "CRITICAL"
    assert crit_res["score"] >= 70.0
    assert crit_res["data_completeness_pct"] == 100.0


def test_metric_direction_and_explainability_reproducibility():
    base = VulnerabilityScoringEngine.compute_village_vulnerability_detailed(
        demographics={"population": 1500, "children_under_5": 150, "elderly_population": 120, "literacy_rate": 65.0, "road_access": "Paved"},
        accessibility={"distance_to_phc_km": 6.0, "travel_time_to_phc_minutes": 20.0, "road_type": "Asphalt", "flood_prone_indicator": "LOW"},
        district_indicators={"anc_coverage": 80.0, "institutional_delivery": 88.0, "immunization_coverage": 80.0},
        anganwadi={"children_screened": 60, "sam_cases": 1, "mam_cases": 2},
        weather={"rainfall": 15.0, "heavy_rainfall_warning": "NO", "temperature": 30.0},
        facility_utilization={"opd": 1000},
        facility_resources={"doctors_sanctioned": 2, "doctors_in_position": 1, "nurses_sanctioned": 4, "nurses_in_position": 2, "medicine_stock_days": 15},
        historical_data={"historical_outbreak_score": 40.0},
    )
    # Better coverage/utilization reduces risk; longer travel/more SAM cases increases risk
    better_imm = VulnerabilityScoringEngine.compute_village_vulnerability_detailed(
        district_indicators={"anc_coverage": 80.0, "institutional_delivery": 88.0, "immunization_coverage": 95.0}
    )
    worse_imm = VulnerabilityScoringEngine.compute_village_vulnerability_detailed(
        district_indicators={"anc_coverage": 80.0, "institutional_delivery": 88.0, "immunization_coverage": 60.0}
    )
    assert worse_imm["subscores"]["immunization_coverage"] > better_imm["subscores"]["immunization_coverage"]

    # Reproducibility & point attribution sum matches composite score within rounding tolerance
    impact_sum = round(sum(d["impact_points"] for d in base["all_dimensions"]), 1)
    assert abs(impact_sum - base["score"]) <= 0.2
    assert len(base["top_factors"]) == 6
