"""
Reproducible Database Seeding & Ingestion Pipeline for RuralPulse.

Builds all baseline tables from the 11 canonical CSV datasets in DATASETS_DIR,
aligns settlement coordinates within authoritative 31 district boundaries, computes
10-dimensional v2.0.0 vulnerability scores, seeds initial recommendations/alerts/MMU
missions, and provisions RBAC accounts cleanly without hardcoded passwords.
"""

import csv
import json
import os
import secrets
import zlib
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.db_migrations import run_migrations
from app.models.domain import (
    AIRecommendation,
    Alert,
    AnganwadiNutrition,
    DataAvailabilityMatrix,
    HealthFacility,
    HealthIndicators,
    HealthServiceUtilization,
    LGDVillage,
    MMUMission,
    MMUOperation,
    OperationalResources,
    User,
    VillageAccessibility,
    VillageDemographics,
    VulnerabilityScore,
    WeatherHazard,
)
from app.services.audit_service import AuditLogger
from app.services.auth_service import get_password_hash
from app.services.geo_alignment import align_point_to_district
from app.services.recommendation_engine import RecommendationEngine
from app.services.scoring_engine import VulnerabilityScoringEngine


def _parse_float(val: Any, default: Optional[float] = 0.0) -> Optional[float]:
    try:
        return float(val) if val is not None and str(val).strip() != "" else default
    except (ValueError, TypeError):
        return default


def _parse_int(val: Any, default: Optional[int] = 0) -> Optional[int]:
    try:
        return int(float(val)) if val is not None and str(val).strip() != "" else default
    except (ValueError, TypeError):
        return default


def _provision_initial_users(db: Session) -> None:
    """Ensures initial RBAC accounts exist cleanly without hardcoded credentials in code."""
    if db.query(User).count() > 0:
        return

    if settings.DEMO_MODE and settings.ENVIRONMENT.lower() != "production":
        from app.db_migrations import _sync_demo_users

        ephemeral_pwd = settings.DEMO_USER_PASSWORD.strip() or secrets.token_urlsafe(12)
        _sync_demo_users(override_password=ephemeral_pwd)
        print("[OK] Provisioned 7-role demonstration RBAC accounts.")
        if not settings.DEMO_USER_PASSWORD.strip():
            print(f"[NOTICE] Generated temporary local evaluation password (printed once): {ephemeral_pwd}")
        return

    bootstrap_pwd = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "").strip()
    if bootstrap_pwd:
        admin_email = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "state_admin@karnataka.gov.in").strip().lower()
        db.add(User(
            email=admin_email,
            hashed_password=get_password_hash(bootstrap_pwd),
            full_name="Initial State Administrator",
            role="STATE_ADMIN",
            is_active=True,
            is_demo=False,
        ))
        db.commit()
        print(f"[OK] Bootstrapped initial STATE_ADMIN account: {admin_email}")


def seed_database() -> None:
    print("--- Starting Reproducible RuralPulse Database Seeding ---")
    Base.metadata.create_all(bind=engine)
    run_migrations()

    db: Session = SessionLocal()
    try:
        if db.query(LGDVillage).count() > 0:
            print("[INFO] Database already contains seeded village data. Skipping re-seeding.")
            _provision_initial_users(db)
            return

        datasets_dir = settings.DATASETS_DIR
        if not os.path.isdir(datasets_dir):
            raise FileNotFoundError(f"Datasets directory not found: {datasets_dir}")
        print(f"[INFO] Reading canonical CSV datasets from: {datasets_dir}")

        # 1. LGD Villages Master
        lgd_records: List[LGDVillage] = []
        lgd_path = os.path.join(datasets_dir, "01_lgd_karnataka_administrative_master.csv")
        if os.path.exists(lgd_path):
            with open(lgd_path, mode="r", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    v_code = _parse_int(row.get("village_code"))
                    d_code = _parse_int(row.get("district_code"))
                    t_code = _parse_int(row.get("taluk_code"))
                    lat, lon, prec = align_point_to_district(
                        d_code, t_code, v_code,
                        _parse_float(row.get("latitude"), None),
                        _parse_float(row.get("longitude"), None),
                    )
                    lgd_records.append(LGDVillage(
                        village_code=v_code,
                        village_name=(row.get("village_name") or "").strip(),
                        state_code=_parse_int(row.get("state_code"), 29),
                        state_name=(row.get("state_name") or "Karnataka").strip(),
                        district_code=d_code,
                        district_name=(row.get("district_name") or "").strip(),
                        taluk_code=t_code,
                        taluk_name=(row.get("taluk_name") or "").strip(),
                        gram_panchayat_code=_parse_int(row.get("gram_panchayat_code"), None),
                        gram_panchayat_name=(row.get("gram_panchayat_name") or "").strip(),
                        latitude=lat,
                        longitude=lon,
                        coordinate_precision=prec,
                        source=row.get("source"),
                        source_url=row.get("source_url"),
                        retrieval_date=row.get("retrieval_date"),
                        record_status=row.get("record_status", "ACTIVE"),
                    ))
            db.bulk_save_objects(lgd_records)
            db.commit()
            print(f"[OK] Ingested {len(lgd_records):,} LGD villages.")

        # 2. Demographics & Amenities
        demo_dict: Dict[int, Dict[str, Any]] = {}
        demo_path = os.path.join(datasets_dir, "02_karnataka_village_demographics_infrastructure.csv")
        if os.path.exists(demo_path):
            demo_objects = []
            with open(demo_path, mode="r", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    v_code = _parse_int(row.get("village_code"))
                    demo_objects.append(VillageDemographics(
                        village_code=v_code,
                        population=_parse_int(row.get("population")),
                        male_population=_parse_int(row.get("male_population")),
                        female_population=_parse_int(row.get("female_population")),
                        children_under_5=_parse_int(row.get("children_under_5")),
                        elderly_population=_parse_int(row.get("elderly_population")),
                        households=_parse_int(row.get("households")),
                        literacy_rate=_parse_float(row.get("literacy_rate")),
                        drinking_water_access=row.get("drinking_water_access"),
                        electricity_access=row.get("electricity_access"),
                        road_access=row.get("road_access"),
                        telecom_connectivity=row.get("telecom_connectivity"),
                        internet_connectivity=row.get("internet_connectivity"),
                        source=row.get("source"),
                        source_year=_parse_int(row.get("source_year"), None),
                        geographic_granularity=row.get("geographic_granularity"),
                        source_url=row.get("source_url"),
                    ))
                    demo_dict[v_code] = row
            db.bulk_save_objects(demo_objects)
            db.commit()
            print(f"[OK] Ingested {len(demo_objects):,} demographic records.")

        # 3. Health Facilities
        fac_res_map: Dict[str, Dict[str, Any]] = {}
        fac_by_dist: Dict[int, str] = {}
        fac_path = os.path.join(datasets_dir, "03_karnataka_health_facility_master.csv")
        if os.path.exists(fac_path):
            fac_objects = []
            with open(fac_path, mode="r", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    fid = row.get("facility_id")
                    d_code = _parse_int(row.get("district_code"))
                    t_code = _parse_int(row.get("taluk_code"))
                    v_code = _parse_int(row.get("village_code"), None)
                    seed_val = v_code if v_code else zlib.crc32(str(fid or "").encode("utf-8")) % 1000000
                    lat, lon, _ = align_point_to_district(
                        d_code, t_code, seed_val,
                        _parse_float(row.get("latitude"), None),
                        _parse_float(row.get("longitude"), None),
                    )
                    obj = HealthFacility(
                        facility_id=fid,
                        facility_name=row.get("facility_name"),
                        facility_type=row.get("facility_type"),
                        sub_centre_or_phc_or_chc=row.get("sub_centre_or_phc_or_chc"),
                        district_code=d_code,
                        taluk_code=t_code,
                        village_code=v_code,
                        latitude=lat,
                        longitude=lon,
                        beds=_parse_int(row.get("beds")),
                        doctors_sanctioned=_parse_int(row.get("doctors_sanctioned")),
                        doctors_in_position=_parse_int(row.get("doctors_in_position")),
                        nurses_sanctioned=_parse_int(row.get("nurses_sanctioned")),
                        nurses_in_position=_parse_int(row.get("nurses_in_position")),
                        anm_available=_parse_int(row.get("anm_available")),
                        facility_status=row.get("facility_status", "FUNCTIONAL"),
                        source=row.get("source"),
                        source_date=row.get("source_date"),
                        source_url=row.get("source_url"),
                    )
                    fac_objects.append(obj)
                    fac_res_map[fid] = {
                        "doctors_sanctioned": obj.doctors_sanctioned,
                        "doctors_in_position": obj.doctors_in_position,
                        "nurses_sanctioned": obj.nurses_sanctioned,
                        "nurses_in_position": obj.nurses_in_position,
                    }
                    fac_by_dist.setdefault(d_code, fid)
            db.bulk_save_objects(fac_objects)
            db.commit()
            print(f"[OK] Ingested {len(fac_objects):,} health facilities.")

        # 4. Health Service Utilization
        util_dict: Dict[str, Dict[str, Any]] = {}
        util_path = os.path.join(datasets_dir, "04_karnataka_health_service_utilization.csv")
        if os.path.exists(util_path):
            util_objects = []
            with open(util_path, mode="r", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    fid = row.get("facility_id")
                    util_objects.append(HealthServiceUtilization(
                        facility_id=fid,
                        village_code=_parse_int(row.get("village_code"), None),
                        district_code=_parse_int(row.get("district_code")),
                        taluk_code=_parse_int(row.get("taluk_code")),
                        reporting_period=row.get("reporting_period"),
                        opd=_parse_int(row.get("opd")),
                        ipd=_parse_int(row.get("ipd")),
                        anc_visits=_parse_int(row.get("anc_visits")),
                        pnc_visits=_parse_int(row.get("pnc_visits")),
                        institutional_deliveries=_parse_int(row.get("institutional_deliveries")),
                        immunization_sessions=_parse_int(row.get("immunization_sessions")),
                        children_immunized=_parse_int(row.get("children_immunized")),
                        high_risk_pregnancies=_parse_int(row.get("high_risk_pregnancies")),
                        referrals=_parse_int(row.get("referrals")),
                        outreach_sessions=_parse_int(row.get("outreach_sessions")),
                        source=row.get("source"),
                        source_date=row.get("source_date"),
                        source_url=row.get("source_url"),
                        geographic_granularity=row.get("geographic_granularity"),
                    ))
                    if fid:
                        util_dict[fid] = {"opd": _parse_int(row.get("opd"), None)}
            db.bulk_save_objects(util_objects)
            db.commit()
            print(f"[OK] Ingested {len(util_objects):,} utilization records.")

        # 5. District Health Indicators
        ind_dict: Dict[int, Dict[str, Any]] = {}
        ind_path = os.path.join(datasets_dir, "05_karnataka_health_indicators.csv")
        if os.path.exists(ind_path):
            ind_objects = []
            with open(ind_path, mode="r", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    d_code = _parse_int(row.get("district_code"))
                    ind_objects.append(HealthIndicators(
                        geographic_level=row.get("geographic_level"),
                        geographic_code=_parse_int(row.get("geographic_code"), None),
                        geographic_name=row.get("geographic_name"),
                        district_code=d_code,
                        reporting_period=row.get("reporting_period"),
                        immunization_coverage=_parse_float(row.get("immunization_coverage"), None),
                        anc_coverage=_parse_float(row.get("anc_coverage"), None),
                        institutional_delivery=_parse_float(row.get("institutional_delivery"), None),
                        maternal_health_indicators=row.get("maternal_health_indicators"),
                        child_health_indicators=row.get("child_health_indicators"),
                        nutrition_indicators=row.get("nutrition_indicators"),
                        mortality_indicators=row.get("mortality_indicators"),
                        disease_indicators=row.get("disease_indicators"),
                        source=row.get("source"),
                        source_year=_parse_int(row.get("source_year"), None),
                        source_url=row.get("source_url"),
                    ))
                    ind_dict[d_code] = row
            db.bulk_save_objects(ind_objects)
            db.commit()
            print(f"[OK] Ingested {len(ind_objects):,} health indicator records.")

        # 6. Anganwadi Nutrition
        ang_dict: Dict[int, Dict[str, Any]] = {}
        ang_path = os.path.join(datasets_dir, "06_karnataka_anganwadi_nutrition.csv")
        if os.path.exists(ang_path):
            ang_objects = []
            with open(ang_path, mode="r", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    v_code = _parse_int(row.get("village_code"))
                    ang_objects.append(AnganwadiNutrition(
                        anganwadi_id=row.get("anganwadi_id"),
                        anganwadi_name=row.get("anganwadi_name"),
                        village_code=v_code,
                        district_code=_parse_int(row.get("district_code")),
                        taluk_code=_parse_int(row.get("taluk_code")),
                        children_registered=_parse_int(row.get("children_registered")),
                        children_screened=_parse_int(row.get("children_screened")),
                        sam_cases=_parse_int(row.get("sam_cases")),
                        mam_cases=_parse_int(row.get("mam_cases")),
                        malnutrition_cases=_parse_int(row.get("malnutrition_cases")),
                        nutrition_services=row.get("nutrition_services"),
                        medicine_availability=row.get("medicine_availability"),
                        drinking_water=row.get("drinking_water"),
                        toilet_availability=row.get("toilet_availability"),
                        worker_available=row.get("worker_available"),
                        helper_available=row.get("helper_available"),
                        doctor_visit=row.get("doctor_visit"),
                        last_inspection_date=row.get("last_inspection_date"),
                        source=row.get("source"),
                        source_date=row.get("source_date"),
                        source_url=row.get("source_url"),
                    ))
                    ang_dict[v_code] = row
            db.bulk_save_objects(ang_objects)
            db.commit()
            print(f"[OK] Ingested {len(ang_objects):,} Anganwadi nutrition records.")

        # 7. Weather Hazards
        wx_dict: Dict[int, Dict[str, Any]] = {}
        wx_path = os.path.join(datasets_dir, "07_karnataka_weather_hazard_realtime.csv")
        if os.path.exists(wx_path):
            wx_objects = []
            with open(wx_path, mode="r", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    d_code = _parse_int(row.get("district_code"))
                    wx_objects.append(WeatherHazard(
                        timestamp=row.get("timestamp"),
                        district_code=d_code,
                        district_name=row.get("district_name"),
                        taluk_code=_parse_int(row.get("taluk_code"), None),
                        taluk_name=row.get("taluk_name"),
                        weather_station_id=row.get("weather_station_id"),
                        latitude=_parse_float(row.get("latitude"), None),
                        longitude=_parse_float(row.get("longitude"), None),
                        rainfall=_parse_float(row.get("rainfall"), None),
                        temperature=_parse_float(row.get("temperature"), None),
                        humidity=_parse_float(row.get("humidity"), None),
                        wind_speed=_parse_float(row.get("wind_speed"), None),
                        weather_warning=row.get("weather_warning"),
                        heavy_rainfall_warning=row.get("heavy_rainfall_warning"),
                        forecast_rainfall=_parse_float(row.get("forecast_rainfall"), None),
                        forecast_date=row.get("forecast_date"),
                        source=row.get("source"),
                        source_url=row.get("source_url"),
                        retrieval_timestamp=row.get("retrieval_timestamp"),
                    ))
                    wx_dict[d_code] = row
            db.bulk_save_objects(wx_objects)
            db.commit()
            print(f"[OK] Ingested {len(wx_objects):,} weather hazard records.")

        # 8. Village Accessibility
        acc_dict: Dict[int, Dict[str, Any]] = {}
        acc_path = os.path.join(datasets_dir, "08_karnataka_village_health_accessibility.csv")
        if os.path.exists(acc_path):
            acc_objects = []
            with open(acc_path, mode="r", encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    v_code = _parse_int(row.get("village_code"))
                    acc_objects.append(VillageAccessibility(
                        village_code=v_code,
                        nearest_phc_id=row.get("nearest_phc_id"),
                        nearest_chc_id=row.get("nearest_chc_id"),
                        distance_to_phc_km=_parse_float(row.get("distance_to_phc_km"), None),
                        travel_time_to_phc_minutes=_parse_float(row.get("travel_time_to_phc_minutes"), None),
                        distance_to_chc_km=_parse_float(row.get("distance_to_chc_km"), None),
                        travel_time_to_chc_minutes=_parse_float(row.get("travel_time_to_chc_minutes"), None),
                        road_type=row.get("road_type"),
                        road_accessibility=row.get("road_accessibility"),
                        flood_prone_indicator=row.get("flood_prone_indicator"),
                        elevation=_parse_float(row.get("elevation"), None),
                        river_crossing_risk=row.get("river_crossing_risk"),
                        source=row.get("source"),
                        calculation_method=row.get("calculation_method"),
                        calculation_date=row.get("calculation_date"),
                    ))
                    acc_dict[v_code] = row
            db.bulk_save_objects(acc_objects)
            db.commit()
            print(f"[OK] Ingested {len(acc_objects):,} accessibility records.")

        # 9-11. Protected Operational Status, MMU Fleet, and Provenance Matrix
        res_path = os.path.join(datasets_dir, "09_karnataka_health_operational_resources.csv")
        if os.path.exists(res_path):
            with open(res_path, mode="r", encoding="utf-8-sig") as f:
                res_objects = [
                    OperationalResources(
                        facility_id=row.get("facility_id"),
                        village_code=_parse_int(row.get("village_code"), None),
                        timestamp=row.get("timestamp"),
                        vaccine_name=row.get("vaccine_name"),
                        vaccine_stock=row.get("vaccine_stock"),
                        vaccine_stock_days=row.get("vaccine_stock_days"),
                        ifa_stock=row.get("ifa_stock"),
                        ifa_stock_days=row.get("ifa_stock_days"),
                        essential_medicine_stock=row.get("essential_medicine_stock"),
                        medicine_stock_days=row.get("medicine_stock_days"),
                        doctor_available=row.get("doctor_available"),
                        nurse_available=row.get("nurse_available"),
                        anm_available=row.get("anm_available"),
                        source=row.get("source"),
                        data_status=row.get("data_status"),
                    )
                    for row in csv.DictReader(f)
                ]
            db.bulk_save_objects(res_objects)
            db.commit()
            print(f"[OK] Ingested {len(res_objects):,} operational resource records.")

        mmu_path = os.path.join(datasets_dir, "10_karnataka_mmu_operations.csv")
        if os.path.exists(mmu_path):
            with open(mmu_path, mode="r", encoding="utf-8-sig") as f:
                mmu_objects = [
                    MMUOperation(
                        mmu_id=row.get("mmu_id"),
                        mmu_name=row.get("mmu_name"),
                        district_code=_parse_int(row.get("district_code")),
                        taluk_code=_parse_int(row.get("taluk_code")),
                        current_latitude=row.get("current_latitude"),
                        current_longitude=row.get("current_longitude"),
                        timestamp=row.get("timestamp"),
                        status="AVAILABLE" if str(row.get("status") or "").strip().upper() == "AVAILABLE" else "ASSIGNED",
                        vehicle_status="OPERATIONAL",
                        assigned_area=row.get("assigned_area"),
                        current_mission=row.get("current_mission"),
                        available_from=row.get("available_from"),
                        patients_served=row.get("patients_served"),
                        last_service_date=row.get("last_service_date"),
                        source=row.get("source"),
                        data_status=row.get("data_status"),
                    )
                    for row in csv.DictReader(f)
                ]
            db.bulk_save_objects(mmu_objects)
            db.commit()
            print(f"[OK] Ingested {len(mmu_objects):,} MMU fleet records.")

        matrix_path = os.path.join(datasets_dir, "11_karnataka_health_data_availability_matrix.csv")
        if os.path.exists(matrix_path):
            with open(matrix_path, mode="r", encoding="utf-8-sig") as f:
                matrix_objects = [
                    DataAvailabilityMatrix(
                        dataset=row.get("dataset"),
                        field=row.get("field"),
                        source_organization=row.get("source_organization"),
                        source_name=row.get("source_name"),
                        source_url=row.get("source_url"),
                        geographic_granularity=row.get("geographic_granularity"),
                        temporal_granularity=row.get("temporal_granularity"),
                        update_frequency=row.get("update_frequency"),
                        historical_coverage=row.get("historical_coverage"),
                        real_time_available=row.get("real_time_available"),
                        publicly_accessible=row.get("publicly_accessible"),
                        api_available=row.get("api_available"),
                        download_available=row.get("download_available"),
                        license=row.get("license"),
                        data_quality_notes=row.get("data_quality_notes"),
                        missingness=row.get("missingness"),
                        access_requirements=row.get("access_requirements"),
                    )
                    for row in csv.DictReader(f)
                ]
            db.bulk_save_objects(matrix_objects)
            db.commit()
            print(f"[OK] Ingested {len(matrix_objects):,} data provenance records.")

        # 12. Compute 10-Dimensional Vulnerability Scores v2.0.0
        now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
        villages = db.query(LGDVillage).all()
        score_objects: List[VulnerabilityScore] = []
        recommendations_to_create: List[AIRecommendation] = []
        alerts_to_create: List[Alert] = []

        for v in villages:
            vc = v.village_code
            dc = v.district_code
            ac_row = acc_dict.get(vc, {})
            ind_row = ind_dict.get(dc, {})
            ang_row = ang_dict.get(vc, {})
            phc_id = ac_row.get("nearest_phc_id") or fac_by_dist.get(dc)

            res = VulnerabilityScoringEngine.compute_village_vulnerability_detailed(
                demographics=demo_dict.get(vc),
                accessibility=ac_row,
                district_indicators=ind_row,
                anganwadi=ang_row,
                weather=wx_dict.get(dc),
                facility_utilization=util_dict.get(phc_id, {}),
                facility_resources=fac_res_map.get(phc_id, {}),
                historical_data={"disease_indicators": ind_row.get("disease_indicators")},
            )
            subs = res["subscores"]
            score_objects.append(VulnerabilityScore(
                village_code=vc,
                score=res["score"],
                risk_level=res["risk_level"],
                predicted_score_7d=res["predicted_score_7d"],
                healthcare_access_subscore=subs["healthcare_access"],
                maternal_child_subscore=subs["maternal_child_health"],
                immunization_subscore=subs["immunization_coverage"],
                nutrition_subscore=subs["nutrition_malnutrition"],
                infra_subscore=subs["infrastructure"],
                demographic_subscore=subs["demographics"],
                resource_subscore=subs["operational_resources"],
                environmental_subscore=subs["weather_environmental"],
                utilization_subscore=subs["service_utilization"],
                trend_subscore=subs["historical_trend"],
                shap_json=json.dumps(subs),
                top_contributing_factors_json=json.dumps(res["top_factors"]),
                scoring_version=res["scoring_version"],
                data_completeness_pct=res["data_completeness_pct"],
                missing_dimensions_json=json.dumps(res["missing_dimensions"]),
                calculated_at=now_utc,
            ))

            if res["score"] >= 50.0 and len(recommendations_to_create) < 250:
                recs = RecommendationEngine.generate_recommendations_for_village(
                    village_code=vc,
                    village_name=v.village_name,
                    vulnerability_score=res["score"],
                    risk_level=res["risk_level"],
                    subscores=subs,
                    top_factors=res["top_factors"],
                    accessibility=ac_row,
                    anganwadi=ang_row,
                )
                for r in recs:
                    recommendations_to_create.append(AIRecommendation(
                        village_code=r["village_code"],
                        action=r["action"],
                        reason=r["reason"],
                        priority=r["priority"],
                        expected_impact=r["expected_impact"],
                        required_resources=r["required_resources"],
                        suggested_deadline=r["suggested_deadline"],
                        confidence=r["confidence"],
                        supporting_indicators_json=json.dumps(r["supporting_indicators"]),
                        source=r.get("source", "DETERMINISTIC_RULES_V2"),
                        status="PENDING_REVIEW",
                    ))

            if (res["score"] >= 58.0 or "HIGH" in str(ac_row.get("flood_prone_indicator", "")).upper()) and len(alerts_to_create) < 100:
                alerts_to_create.append(Alert(
                    village_code=vc,
                    district_code=dc,
                    alert_type="HIGH_VULNERABILITY_SPIKE" if res["score"] >= 58.0 else "FLOOD_HAZARD_ALERT",
                    title=f"High Risk Alert: {v.village_name} ({v.taluk_name})",
                    description=f"Village {v.village_name} scored {res['score']}/100 ({res['risk_level']}).",
                    severity="HIGH",
                    status="OPEN",
                    recommended_action="Evaluate village for MMU outreach scheduling.",
                ))

        db.bulk_save_objects(score_objects)
        db.commit()
        print(f"[OK] Computed v2.0.0 vulnerability scores for {len(score_objects):,} villages.")

        if recommendations_to_create:
            db.bulk_save_objects(recommendations_to_create[:250])
            db.commit()
        if alerts_to_create:
            db.bulk_save_objects(alerts_to_create[:100])
            db.commit()

        # 13. Seed Initial Valid MMU Missions & Users
        sample_villages = db.query(LGDVillage).filter(LGDVillage.district_code == 524).limit(2).all()
        if len(sample_villages) >= 2:
            db.add_all([
                MMUMission(
                    mmu_id="KA-MMU-524-01",
                    village_code=sample_villages[0].village_code,
                    district_code=sample_villages[0].district_code,
                    taluk_code=sample_villages[0].taluk_code,
                    mission_name=f"{sample_villages[0].village_name} Vulnerability Outreach Mission",
                    scheduled_date=now_utc.strftime("%Y-%m-%d"),
                    status="ASSIGNED",
                    priority="HIGH",
                    beneficiaries_targeted=75,
                    assigned_by="Dr. Vijaykumar Patil (Demo DHO Bagalkote)",
                ),
                MMUMission(
                    mmu_id="KA-MMU-524-01",
                    village_code=sample_villages[1].village_code,
                    district_code=sample_villages[1].district_code,
                    taluk_code=sample_villages[1].taluk_code,
                    mission_name=f"{sample_villages[1].village_name} Maternal & Child Outreach",
                    scheduled_date=now_utc.strftime("%Y-%m-%d"),
                    status="ASSIGNED",
                    priority="HIGH",
                    beneficiaries_targeted=60,
                    assigned_by="Dr. Vijaykumar Patil (Demo DHO Bagalkote)",
                ),
            ])
            db.commit()

        _provision_initial_users(db)

        AuditLogger.log_action(
            db=db,
            user_id="SYSTEM",
            user_role="SYS_ADMIN",
            action="DATABASE_INIT_AND_INGESTION",
            resource="LGD_MASTER_DATASETS",
            target_record="BOOTSTRAP_V2",
            outcome="SUCCESS",
            details={"status": "SUCCESS", "total_villages": len(lgd_records)},
        )
        print("=== DATABASE SEEDING COMPLETE ===")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
