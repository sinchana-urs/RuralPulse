import json
from typing import Dict, Any, Tuple, List, Optional

SCORING_VERSION = "2.0.0"

# Authoritative 10-Dimensional Weights (Sum = 1.00 / 100%)
DIMENSION_WEIGHTS = {
    "healthcare_access": 0.20,
    "maternal_child_health": 0.15,
    "immunization_coverage": 0.15,
    "nutrition_malnutrition": 0.10,
    "infrastructure": 0.10,
    "demographics": 0.10,
    "operational_resources": 0.05,
    "weather_environmental": 0.05,
    "service_utilization": 0.05,
    "historical_trend": 0.05,
}

# Precautionary conservative baseline assigned when a dimension has missing data
# so missing health records are NEVER silently treated as zero risk.
MISSING_DATA_CONSERVATIVE_SCORE = 50.0


def safe_float(val, default: Optional[float] = None) -> Optional[float]:
    try:
        if val is None or str(val).strip() == "":
            return default
        return float(val)
    except (ValueError, TypeError):
        return default


def safe_int(val, default: Optional[int] = None) -> Optional[int]:
    try:
        if val is None or str(val).strip() == "":
            return default
        return int(float(val))
    except (ValueError, TypeError):
        return default


def classify_risk_level(score: float) -> str:
    """Documented risk tier thresholds: 0-29 Low, 30-49 Medium, 50-69 High, 70-100 Critical."""
    if score >= 70.0:
        return "CRITICAL"
    if score >= 50.0:
        return "HIGH"
    if score >= 30.0:
        return "MEDIUM"
    return "LOW"


DIMENSION_LABELS: Dict[str, str] = {
    "healthcare_access": "Healthcare Accessibility (20%)",
    "maternal_child_health": "Maternal & Child Health (15%)",
    "immunization_coverage": "Immunization Coverage (15%)",
    "nutrition_malnutrition": "Nutrition & Malnutrition (10%)",
    "infrastructure": "Infrastructure Amenities (10%)",
    "demographics": "Demographic Burden (10%)",
    "operational_resources": "Operational Resources (5%)",
    "weather_environmental": "Weather Hazards (5%)",
    "service_utilization": "Service Utilization (5%)",
    "historical_trend": "Historical Disease Trend (5%)",
}


def build_classification_reason(
    score: float,
    risk_level: str,
    factors: List[Dict[str, Any]],
    missing_dimensions: List[str],
) -> str:
    """Produces a deterministic explanation of why the score falls into its risk tier."""
    tier_rule = {
        "CRITICAL": ">= 70.0 (CRITICAL threshold)",
        "HIGH": "50.0–69.9 (HIGH threshold)",
        "MEDIUM": "30.0–49.9 (MEDIUM threshold)",
        "LOW": "< 30.0 (LOW threshold)",
    }.get(risk_level, risk_level)
    sorted_f = sorted(factors, key=lambda x: x.get("impact_points", 0.0), reverse=True)
    top_str = ", ".join(
        f"{f.get('factor_name', f.get('dimension'))}: +{f.get('impact_points', 0.0)} pts"
        for f in sorted_f[:3]
    )
    comp_note = f"{len(missing_dimensions)} dimension(s) used 50.0 conservative missing baseline" if missing_dimensions else "all 10 dimensions backed by non-missing records"
    return f"Composite score {score:.1f}/100 falls within {tier_rule}. Top contributors: {top_str}. Completeness: {comp_note}."


def expand_all_dimensions(
    subscores: Dict[str, float],
    missing_dimensions: List[str],
    top_factors: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Reconstructs the complete 10-dimension table sorted by impact_points descending."""
    expl_by_dim = {f.get("dimension"): f.get("explanation", "") for f in top_factors if f.get("dimension")}
    rows: List[Dict[str, Any]] = []
    for dim, weight in DIMENSION_WEIGHTS.items():
        dim_score = round(float(subscores.get(dim, MISSING_DATA_CONSERVATIVE_SCORE)), 1)
        pts = round(dim_score * weight, 2)
        is_missing = dim in missing_dimensions
        rows.append({
            "dimension": dim,
            "factor_name": DIMENSION_LABELS[dim],
            "weight_pct": int(weight * 100),
            "dimension_score": dim_score,
            "impact_points": pts,
            "is_missing_data": is_missing,
            "explanation": expl_by_dim.get(
                dim,
                "Conservative baseline 50.0 applied (upstream data unavailable)"
                if is_missing
                else f"Recorded dimension risk score: {dim_score:.1f}/100",
            ),
        })
    rows.sort(key=lambda x: x["impact_points"], reverse=True)
    return rows


class VulnerabilityScoringEngine:
    """
    0-100 Explainable 10-Dimensional Vulnerability Index Engine for Karnataka Villages.
    Enforces exact documented weights summing to 100%, transparent missing-data flags,
    and deterministic, reproducible point-contribution explanations.
    """

    @staticmethod
    def compute_village_vulnerability_detailed(
        demographics: Optional[Dict[str, Any]] = None,
        accessibility: Optional[Dict[str, Any]] = None,
        district_indicators: Optional[Dict[str, Any]] = None,
        anganwadi: Optional[Dict[str, Any]] = None,
        weather: Optional[Dict[str, Any]] = None,
        facility_utilization: Optional[Dict[str, Any]] = None,
        facility_resources: Optional[Dict[str, Any]] = None,
        historical_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        demographics = demographics or {}
        accessibility = accessibility or {}
        district_indicators = district_indicators or {}
        anganwadi = anganwadi or {}
        weather = weather or {}
        facility_utilization = facility_utilization or {}
        facility_resources = facility_resources or {}
        historical_data = historical_data or {}

        missing_dimensions: List[str] = []

        # 1. Healthcare Accessibility (20%)
        travel_time_phc = safe_float(accessibility.get("travel_time_to_phc_minutes"))
        distance_phc = safe_float(accessibility.get("distance_to_phc_km"))
        road_type = str(accessibility.get("road_type") or "").upper()
        flood_risk = str(accessibility.get("flood_prone_indicator") or "").upper()

        if travel_time_phc is None and distance_phc is None:
            access_score = MISSING_DATA_CONSERVATIVE_SCORE
            missing_dimensions.append("healthcare_access")
            access_expl = "Accessibility survey missing (conservative baseline 50.0 applied)"
        else:
            tt = travel_time_phc if travel_time_phc is not None else 30.0
            dk = distance_phc if distance_phc is not None else 5.0
            access_score = (tt / 45.0) * 60.0 + (dk / 15.0) * 25.0
            if "UNPAVED" in road_type or "GRAVEL" in road_type or "KUTCHA" in road_type:
                access_score += 15.0
            if "HIGH" in flood_risk or "YES" in flood_risk:
                access_score += 15.0
            access_score = min(100.0, max(0.0, access_score))
            access_expl = f"{tt:.0f} mins travel / {dk:.1f} km to PHC ({road_type or 'Road N/A'}, Flood: {flood_risk or 'N/A'})"

        # 2. Maternal & Child Health (15%)
        anc_coverage = safe_float(district_indicators.get("anc_coverage"))
        inst_delivery = safe_float(district_indicators.get("institutional_delivery"))
        if anc_coverage is None and inst_delivery is None:
            maternal_score = MISSING_DATA_CONSERVATIVE_SCORE
            missing_dimensions.append("maternal_child_health")
            maternal_expl = "District ANC/delivery data missing (conservative baseline 50.0 applied)"
        else:
            anc = anc_coverage if anc_coverage is not None else 75.0
            inst = inst_delivery if inst_delivery is not None else 85.0
            maternal_score = min(100.0, max(0.0, (100.0 - anc) * 2.0 + (100.0 - inst) * 1.5))
            maternal_expl = f"{anc:.1f}% 1st-trimester ANC coverage, {inst:.1f}% institutional delivery"

        # 3. Immunization Coverage (15%)
        imm_coverage = safe_float(district_indicators.get("immunization_coverage"))
        if imm_coverage is None:
            imm_score = MISSING_DATA_CONSERVATIVE_SCORE
            missing_dimensions.append("immunization_coverage")
            imm_expl = "Immunization coverage indicator missing (conservative baseline 50.0 applied)"
        else:
            imm_score = min(100.0, max(0.0, (100.0 - imm_coverage) * 2.5))
            imm_expl = f"{imm_coverage:.1f}% under-5 full immunization coverage in district catchment"

        # 4. Nutrition & Malnutrition (10%)
        screened = safe_int(anganwadi.get("children_screened"))
        sam_cases = safe_int(anganwadi.get("sam_cases"))
        mam_cases = safe_int(anganwadi.get("mam_cases"))
        if screened is None and sam_cases is None and mam_cases is None:
            nutrition_score = MISSING_DATA_CONSERVATIVE_SCORE
            missing_dimensions.append("nutrition_malnutrition")
            nutrition_expl = "Anganwadi SAM/MAM screening data missing for village (conservative baseline 50.0 applied)"
        else:
            scr = max(1, screened or 50)
            sam = max(0, sam_cases or 0)
            mam = max(0, mam_cases or 0)
            sam_rate = (sam / scr) * 100.0
            mam_rate = (mam / scr) * 100.0
            nutrition_score = min(
                100.0,
                max(0.0, sam_rate * 25.0 + mam_rate * 10.0 + (20.0 if sam > 0 else 0.0) + (8.0 if mam > 0 else 0.0)),
            )
            nutrition_expl = f"{sam} SAM cases & {mam} MAM cases among {scr} screened children"

        # 5. Infrastructure & Basic Amenities (10%)
        road_acc_raw = demographics.get("road_access")
        water_raw = demographics.get("drinking_water_access")
        telecom_raw = demographics.get("telecom_connectivity")
        if road_acc_raw is None and water_raw is None and telecom_raw is None:
            infra_score = MISSING_DATA_CONSERVATIVE_SCORE
            missing_dimensions.append("infrastructure")
            infra_expl = "Village infrastructure census missing (conservative baseline 50.0 applied)"
        else:
            road_acc = str(road_acc_raw or "").upper()
            drinking_water = str(water_raw or "").upper()
            telecom = str(telecom_raw or "").upper()
            elec = str(demographics.get("electricity_access") or "").upper()
            infra_score = 0.0
            if "UNPAVED" in road_acc or "GRAVEL" in road_acc or "DIRT" in road_acc or "KUTCHA" in road_acc:
                infra_score += 35.0
            if drinking_water and "TAP" not in drinking_water and "PIPED" not in drinking_water:
                infra_score += 25.0
            if "POOR" in telecom or "NO" in telecom or "EDGE" in telecom or "2G" in telecom:
                infra_score += 25.0
            if elec and ("NO" in elec or "POOR" in elec or "LIMITED" in elec):
                infra_score += 15.0
            infra_score = min(100.0, infra_score)
            infra_expl = f"Road: {road_acc or 'N/A'}, Water: {drinking_water or 'N/A'}, Telecom: {telecom or 'N/A'}"

        # 6. Demographic Burden (10%)
        pop = safe_int(demographics.get("population"))
        u5 = safe_int(demographics.get("children_under_5"))
        elderly = safe_int(demographics.get("elderly_population"))
        literacy = safe_float(demographics.get("literacy_rate"))
        if pop is None or pop <= 0:
            demo_score = MISSING_DATA_CONSERVATIVE_SCORE
            missing_dimensions.append("demographics")
            demo_expl = "Village demographic census missing (conservative baseline 50.0 applied)"
        else:
            u5_val = max(0, u5 if u5 is not None else int(pop * 0.08))
            eld_val = max(0, elderly if elderly is not None else int(pop * 0.08))
            lit_val = literacy if literacy is not None else 70.0
            u5_pct = (u5_val / pop) * 100.0
            eld_pct = (eld_val / pop) * 100.0
            demo_score = min(100.0, max(0.0, (u5_pct / 12.0) * 35.0 + (eld_pct / 12.0) * 35.0 + max(0.0, 100.0 - lit_val) * 0.6))
            demo_expl = f"Pop {pop:,} ({u5_val} under-5, {eld_val} elderly, {lit_val:.1f}% literacy)"

        # 7. Operational Resource Availability (5%)
        doc_sanc = safe_int(facility_resources.get("doctors_sanctioned"))
        doc_pos = safe_int(facility_resources.get("doctors_in_position"))
        nur_sanc = safe_int(facility_resources.get("nurses_sanctioned"))
        nur_pos = safe_int(facility_resources.get("nurses_in_position"))
        med_days = safe_float(facility_resources.get("medicine_stock_days"))

        if doc_sanc is None and nur_sanc is None and med_days is None:
            resource_score = MISSING_DATA_CONSERVATIVE_SCORE
            missing_dimensions.append("operational_resources")
            resource_expl = "PHC staffing / DVDMS stock telemetry unavailable (conservative baseline 50.0 applied)"
        else:
            doc_vacancy_pct = max(0.0, ((doc_sanc - (doc_pos or 0)) / doc_sanc) * 100.0) if (doc_sanc and doc_sanc > 0) else 0.0
            nur_vacancy_pct = max(0.0, ((nur_sanc - (nur_pos or 0)) / nur_sanc) * 100.0) if (nur_sanc and nur_sanc > 0) else 0.0
            stock_risk = max(0.0, 100.0 - (med_days / 30.0) * 100.0) if med_days is not None else 35.0
            resource_score = min(100.0, doc_vacancy_pct * 0.45 + nur_vacancy_pct * 0.35 + stock_risk * 0.20)
            resource_expl = f"Catchment staffing: Doctors {doc_pos or 0}/{doc_sanc or 0}, Nurses {nur_pos or 0}/{nur_sanc or 0}"

        # 8. Weather & Environmental Hazards (5%)
        rainfall = safe_float(weather.get("rainfall"))
        warning = str(weather.get("heavy_rainfall_warning") or "").upper()
        temp = safe_float(weather.get("temperature"))
        if rainfall is None and not warning:
            env_score = MISSING_DATA_CONSERVATIVE_SCORE
            missing_dimensions.append("weather_environmental")
            env_expl = "District weather feed missing (conservative baseline 50.0 applied)"
        else:
            rf = rainfall or 0.0
            env_score = (rf / 50.0) * 45.0 + (45.0 if ("YES" in warning or "HIGH" in warning or "RED" in warning) else 0.0)
            if temp is not None and temp >= 40.0:
                env_score += 20.0
            env_score = min(100.0, max(0.0, env_score))
            env_expl = f"Rainfall {rf:.1f}mm | Warning: {warning or 'NONE'}"

        # 9. Service Utilization Deficit (5%)
        opd = safe_int(facility_utilization.get("opd"))
        if opd is None:
            util_score = MISSING_DATA_CONSERVATIVE_SCORE
            missing_dimensions.append("service_utilization")
            util_expl = "PHC outpatient utilization record missing (conservative baseline 50.0 applied)"
        else:
            util_score = min(100.0, max(0.0, 100.0 - (opd / 2000.0 * 100.0)))
            util_expl = f"Catchment PHC OPD volume: {opd:,} visits/period"

        # 10. Historical Trend & Disease Burden (5%)
        hist_risk_val = safe_float(historical_data.get("historical_outbreak_score"))
        if hist_risk_val is None:
            # Parse JSON disease indicators from district health_indicators if supplied
            disease_raw = historical_data.get("disease_indicators") or district_indicators.get("disease_indicators")
            if disease_raw:
                try:
                    d_json = json.loads(disease_raw) if isinstance(disease_raw, str) else disease_raw
                    if isinstance(d_json, dict) and len(d_json) > 0:
                        hist_risk_val = min(100.0, max(15.0, float(sum(float(v) for v in d_json.values() if isinstance(v, (int, float))) / max(1, len(d_json)))))
                except Exception:
                    hist_risk_val = None

        if hist_risk_val is None:
            trend_score = MISSING_DATA_CONSERVATIVE_SCORE
            missing_dimensions.append("historical_trend")
            trend_expl = "Dated multi-period historical outbreak series unavailable (conservative baseline 50.0 applied)"
        else:
            trend_score = min(100.0, max(0.0, hist_risk_val))
            trend_expl = f"Recorded district epidemiological disease trend index: {trend_score:.1f}/100"

        subscores = {
            "healthcare_access": round(access_score, 1),
            "maternal_child_health": round(maternal_score, 1),
            "immunization_coverage": round(imm_score, 1),
            "nutrition_malnutrition": round(nutrition_score, 1),
            "infrastructure": round(infra_score, 1),
            "demographics": round(demo_score, 1),
            "operational_resources": round(resource_score, 1),
            "weather_environmental": round(env_score, 1),
            "service_utilization": round(util_score, 1),
            "historical_trend": round(trend_score, 1),
        }

        # Exact Weighted Composite Score (0.0 - 100.0)
        weighted_sum = sum(subscores[dim] * weight for dim, weight in DIMENSION_WEIGHTS.items())
        total_score = round(min(100.0, max(0.0, weighted_sum)), 1)
        risk_level = classify_risk_level(total_score)

        # Short-term weather sensitivity indicator (transparent projection, bounded 0-100)
        weather_delta = 3.5 if ("YES" in warning or "HIGH" in warning) else 0.5
        predicted_score_7d = round(min(100.0, total_score + weather_delta), 1)

        data_completeness_pct = round(((10 - len(missing_dimensions)) / 10.0) * 100.0, 1)

        # Full Explainable Contribution Factors across all 10 dimensions
        explanations_map = {
            "healthcare_access": ("Healthcare Accessibility (20%)", access_expl),
            "maternal_child_health": ("Maternal & Child Health (15%)", maternal_expl),
            "immunization_coverage": ("Immunization Coverage (15%)", imm_expl),
            "nutrition_malnutrition": ("Nutrition & Malnutrition (10%)", nutrition_expl),
            "infrastructure": ("Infrastructure Amenities (10%)", infra_expl),
            "demographics": ("Demographic Burden (10%)", demo_expl),
            "operational_resources": ("Operational Resources (5%)", resource_expl),
            "weather_environmental": ("Weather Hazards (5%)", env_expl),
            "service_utilization": ("Service Utilization (5%)", util_expl),
            "historical_trend": ("Historical Disease Trend (5%)", trend_expl),
        }

        factor_list = []
        for dim, weight in DIMENSION_WEIGHTS.items():
            label, expl = explanations_map[dim]
            pts = round(subscores[dim] * weight, 2)
            factor_list.append({
                "dimension": dim,
                "factor_name": label,
                "weight_pct": int(weight * 100),
                "dimension_score": subscores[dim],
                "impact_points": pts,
                "is_missing_data": dim in missing_dimensions,
                "explanation": expl,
            })

        factor_list.sort(key=lambda x: x["impact_points"], reverse=True)
        classification_reason = build_classification_reason(
            score=total_score,
            risk_level=risk_level,
            factors=factor_list,
            missing_dimensions=missing_dimensions,
        )

        return {
            "score": total_score,
            "risk_level": risk_level,
            "classification_reason": classification_reason,
            "predicted_score_7d": predicted_score_7d,
            "subscores": subscores,
            "top_factors": factor_list[:6],
            "all_dimensions": factor_list,
            "scoring_version": SCORING_VERSION,
            "data_completeness_pct": data_completeness_pct,
            "missing_dimensions": missing_dimensions,
        }

    @staticmethod
    def compute_village_vulnerability(
        demographics: Dict[str, Any],
        accessibility: Dict[str, Any],
        district_indicators: Dict[str, Any],
        anganwadi: Dict[str, Any],
        weather: Dict[str, Any],
        facility_utilization: Dict[str, Any],
        facility_resources: Optional[Dict[str, Any]] = None,
        historical_data: Optional[Dict[str, Any]] = None,
    ) -> Tuple[float, str, Dict[str, float], List[Dict[str, Any]], float]:
        """Backwards-compatible 5-tuple entrypoint delegating to detailed scorer."""
        res = VulnerabilityScoringEngine.compute_village_vulnerability_detailed(
            demographics=demographics,
            accessibility=accessibility,
            district_indicators=district_indicators,
            anganwadi=anganwadi,
            weather=weather,
            facility_utilization=facility_utilization,
            facility_resources=facility_resources,
            historical_data=historical_data,
        )
        return (
            res["score"],
            res["risk_level"],
            res["subscores"],
            res["top_factors"],
            res["predicted_score_7d"],
        )
