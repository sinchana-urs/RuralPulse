"""Load stage: idempotent transactional UPSERTs + automatic affected-village score refresh."""

import json
import os
import shutil
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from sqlalchemy.orm import Session

from app.config import settings
from app.models.domain import (
    AnganwadiNutrition,
    DataImportHistory,
    HealthFacility,
    HealthIndicators,
    HealthServiceUtilization,
    LGDVillage,
    VillageAccessibility,
    VillageDemographics,
    VulnerabilityScore,
    WeatherHazard,
)
from app.services.phc_matcher import PHCMatchIndex
from app.services.scoring_engine import VulnerabilityScoringEngine


def create_sqlite_snapshot() -> Optional[str]:
    """Creates a pre-import SQLite backup file when running on SQLite."""
    db_url = settings.DATABASE_URL
    if not db_url.startswith("sqlite:///"):
        return None
    db_path = db_url.replace("sqlite:///", "", 1)
    if not os.path.exists(db_path):
        return None
    os.makedirs(settings.DB_BACKUP_DIR, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    bak_path = os.path.join(settings.DB_BACKUP_DIR, f"karnataka_health.bak_{ts}.db")
    shutil.copy2(db_path, bak_path)
    return bak_path


def rescore_affected_villages(
    db: Session,
    village_codes: Set[int],
    district_codes: Set[int],
) -> int:
    """Recomputes 10-D v2.0.0 vulnerability scores for villages touched by an ETL load."""
    if not village_codes and not district_codes:
        return 0

    q = db.query(LGDVillage)
    if village_codes and district_codes:
        q = q.filter(LGDVillage.village_code.in_(village_codes) | LGDVillage.district_code.in_(district_codes))
    elif village_codes:
        q = q.filter(LGDVillage.village_code.in_(village_codes))
    else:
        q = q.filter(LGDVillage.district_code.in_(district_codes))

    villages = q.all()
    if not villages:
        return 0

    target_vc = {v.village_code for v in villages}
    target_dc = {v.district_code for v in villages}

    demo_map = {
        d.village_code: {
            "population": d.population,
            "children_under_5": d.children_under_5,
            "elderly_population": d.elderly_population,
            "literacy_rate": d.literacy_rate,
            "road_access": d.road_access,
            "drinking_water_access": d.drinking_water_access,
            "electricity_access": d.electricity_access,
            "telecom_connectivity": d.telecom_connectivity,
        }
        for d in db.query(VillageDemographics).filter(VillageDemographics.village_code.in_(target_vc)).all()
    }
    acc_rows = db.query(VillageAccessibility).filter(VillageAccessibility.village_code.in_(target_vc)).all()
    acc_map = {
        a.village_code: {
            "nearest_phc_id": a.nearest_phc_id,
            "distance_to_phc_km": a.distance_to_phc_km,
            "travel_time_to_phc_minutes": a.travel_time_to_phc_minutes,
            "road_type": a.road_type,
            "flood_prone_indicator": a.flood_prone_indicator,
        }
        for a in acc_rows
    }
    ind_map = {
        i.district_code: {
            "anc_coverage": i.anc_coverage,
            "institutional_delivery": i.institutional_delivery,
            "immunization_coverage": i.immunization_coverage,
            "disease_indicators": i.disease_indicators,
        }
        for i in db.query(HealthIndicators).filter(HealthIndicators.district_code.in_(target_dc)).all()
    }
    ang_map = {
        a.village_code: {
            "children_screened": a.children_screened,
            "sam_cases": a.sam_cases,
            "mam_cases": a.mam_cases,
        }
        for a in db.query(AnganwadiNutrition).filter(AnganwadiNutrition.village_code.in_(target_vc)).all()
    }
    wx_map = {
        w.district_code: {
            "rainfall": w.rainfall,
            "temperature": w.temperature,
            "heavy_rainfall_warning": w.heavy_rainfall_warning,
        }
        for w in db.query(WeatherHazard).filter(WeatherHazard.district_code.in_(target_dc)).all()
    }
    fac_rows = db.query(HealthFacility).filter(HealthFacility.district_code.in_(target_dc)).all()
    fac_res_map = {
        f.facility_id: {
            "doctors_sanctioned": f.doctors_sanctioned,
            "doctors_in_position": f.doctors_in_position,
            "nurses_sanctioned": f.nurses_sanctioned,
            "nurses_in_position": f.nurses_in_position,
        }
        for f in fac_rows
    }
    phc_index = PHCMatchIndex(fac_rows)
    util_by_fac = {
        u.facility_id: {"opd": u.opd}
        for u in db.query(HealthServiceUtilization).filter(HealthServiceUtilization.district_code.in_(target_dc)).all()
    }
    existing_scores = {
        s.village_code: s
        for s in db.query(VulnerabilityScore).filter(VulnerabilityScore.village_code.in_(target_vc)).all()
    }

    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    updated_count = 0
    for v in villages:
        vc = v.village_code
        dc = v.district_code
        ac_row = acc_map.get(vc, {})
        ind_row = ind_map.get(dc, {})
        phc_match = phc_index.resolve(ac_row.get("nearest_phc_id"), dc, v.taluk_code)
        phc_id = phc_match.facility.facility_id if phc_match.facility else None
        res = VulnerabilityScoringEngine.compute_village_vulnerability_detailed(
            demographics=demo_map.get(vc),
            accessibility=ac_row,
            district_indicators=ind_row,
            anganwadi=ang_map.get(vc),
            weather=wx_map.get(dc),
            facility_utilization=util_by_fac.get(phc_id, {}),
            facility_resources=fac_res_map.get(phc_id, {}),
            historical_data={"disease_indicators": ind_row.get("disease_indicators")},
        )
        subs = res["subscores"]
        obj = existing_scores.get(vc)
        if not obj:
            obj = VulnerabilityScore(village_code=vc)
            db.add(obj)
        obj.score = res["score"]
        obj.risk_level = res["risk_level"]
        obj.predicted_score_7d = res["predicted_score_7d"]
        obj.healthcare_access_subscore = subs["healthcare_access"]
        obj.maternal_child_subscore = subs["maternal_child_health"]
        obj.immunization_subscore = subs["immunization_coverage"]
        obj.nutrition_subscore = subs["nutrition_malnutrition"]
        obj.infra_subscore = subs["infrastructure"]
        obj.demographic_subscore = subs["demographics"]
        obj.resource_subscore = subs["operational_resources"]
        obj.environmental_subscore = subs["weather_environmental"]
        obj.utilization_subscore = subs["service_utilization"]
        obj.trend_subscore = subs["historical_trend"]
        obj.shap_json = json.dumps(subs)
        obj.top_contributing_factors_json = json.dumps(res["top_factors"])
        obj.scoring_version = res["scoring_version"]
        obj.data_completeness_pct = res["data_completeness_pct"]
        obj.missing_dimensions_json = json.dumps(res["missing_dimensions"])
        obj.calculated_at = now_utc
        updated_count += 1

    db.commit()
    return updated_count


def load_transformed_records(
    db: Session,
    dataset_key: str,
    records: List[Dict[str, Any]],
    filename: str,
    uploaded_by: str,
    user_role: str,
    total_rows: int,
    rescore: bool = True,
) -> Tuple[int, int, int, Optional[str], int]:
    """
    Transactionally upserts validated records into SQLAlchemy ORM models, records
    DataImportHistory, and optionally rescores affected villages.
    Returns (inserted, updated, rescored_villages, backup_snapshot_path, import_history_id).
    """
    backup_path = create_sqlite_snapshot()
    inserted = 0
    updated = 0
    affected_villages: Set[int] = set()
    affected_districts: Set[int] = set()

    try:
        if dataset_key == "anganwadi_nutrition":
            for r in records:
                aid = r["anganwadi_id"]
                existing = db.query(AnganwadiNutrition).filter(AnganwadiNutrition.anganwadi_id == aid).first()
                if existing:
                    existing.anganwadi_name = r["anganwadi_name"]
                    existing.village_code = r["village_code"]
                    existing.district_code = r["district_code"]
                    existing.taluk_code = r["taluk_code"]
                    existing.children_registered = r.get("children_registered")
                    existing.children_screened = r["children_screened"]
                    existing.sam_cases = r["sam_cases"]
                    existing.mam_cases = r["mam_cases"]
                    existing.source = r["_etl_source"]
                    existing.source_date = r["_etl_date"]
                    updated += 1
                else:
                    db.add(AnganwadiNutrition(
                        anganwadi_id=aid,
                        anganwadi_name=r["anganwadi_name"],
                        village_code=r["village_code"],
                        district_code=r["district_code"],
                        taluk_code=r["taluk_code"],
                        children_registered=r.get("children_registered"),
                        children_screened=r["children_screened"],
                        sam_cases=r["sam_cases"],
                        mam_cases=r["mam_cases"],
                        source=r["_etl_source"],
                        source_date=r["_etl_date"],
                    ))
                    inserted += 1
                affected_villages.add(r["village_code"])

        elif dataset_key == "health_facilities":
            for r in records:
                fid = r["facility_id"]
                existing = db.query(HealthFacility).filter(HealthFacility.facility_id == fid).first()
                if existing:
                    existing.facility_name = r["facility_name"]
                    existing.facility_type = r["facility_type"]
                    existing.district_code = r["district_code"]
                    existing.taluk_code = r["taluk_code"]
                    if r.get("doctors_sanctioned") is not None:
                        existing.doctors_sanctioned = r["doctors_sanctioned"]
                    if r.get("doctors_in_position") is not None:
                        existing.doctors_in_position = r["doctors_in_position"]
                    if r.get("nurses_sanctioned") is not None:
                        existing.nurses_sanctioned = r["nurses_sanctioned"]
                    if r.get("nurses_in_position") is not None:
                        existing.nurses_in_position = r["nurses_in_position"]
                    if r.get("beds") is not None:
                        existing.beds = r["beds"]
                    existing.source = r["_etl_source"]
                    existing.source_date = r["_etl_date"]
                    updated += 1
                else:
                    db.add(HealthFacility(
                        facility_id=fid,
                        facility_name=r["facility_name"],
                        facility_type=r["facility_type"],
                        district_code=r["district_code"],
                        taluk_code=r["taluk_code"],
                        village_code=r.get("village_code"),
                        latitude=r.get("latitude"),
                        longitude=r.get("longitude"),
                        beds=r.get("beds") if r.get("beds") is not None else 6,
                        doctors_sanctioned=r.get("doctors_sanctioned") if r.get("doctors_sanctioned") is not None else 1,
                        doctors_in_position=r.get("doctors_in_position") if r.get("doctors_in_position") is not None else 1,
                        nurses_sanctioned=r.get("nurses_sanctioned") if r.get("nurses_sanctioned") is not None else 2,
                        nurses_in_position=r.get("nurses_in_position") if r.get("nurses_in_position") is not None else 2,
                        facility_status=r.get("facility_status", "FUNCTIONAL"),
                        source=r["_etl_source"],
                        source_date=r["_etl_date"],
                    ))
                    inserted += 1
                affected_districts.add(r["district_code"])

        elif dataset_key == "weather_hazards":
            for r in records:
                dc = r["district_code"]
                wh = db.query(WeatherHazard).filter(WeatherHazard.district_code == dc).first()
                if wh:
                    wh.rainfall = r["rainfall"]
                    wh.temperature = r["temperature"]
                    wh.heavy_rainfall_warning = r["heavy_rainfall_warning"]
                    wh.retrieval_timestamp = r["_etl_processed_at"]
                    wh.source = r["_etl_source"]
                    updated += 1
                else:
                    db.add(WeatherHazard(
                        timestamp=r["_etl_processed_at"],
                        district_code=dc,
                        district_name=r["district_name"],
                        taluk_code=r["taluk_code"],
                        taluk_name=r["taluk_name"],
                        rainfall=r["rainfall"],
                        temperature=r["temperature"],
                        heavy_rainfall_warning=r["heavy_rainfall_warning"],
                        source=r["_etl_source"],
                        retrieval_timestamp=r["_etl_processed_at"],
                    ))
                    inserted += 1
                affected_districts.add(dc)

        elif dataset_key == "village_demographics":
            for r in records:
                vc = r["village_code"]
                vd = db.query(VillageDemographics).filter(VillageDemographics.village_code == vc).first()
                if vd:
                    vd.population = r["population"]
                    vd.children_under_5 = r["children_under_5"]
                    vd.elderly_population = r["elderly_population"]
                    vd.literacy_rate = r["literacy_rate"]
                    if r.get("road_access"):
                        vd.road_access = r["road_access"]
                    if r.get("drinking_water_access"):
                        vd.drinking_water_access = r["drinking_water_access"]
                    if r.get("electricity_access"):
                        vd.electricity_access = r["electricity_access"]
                    if r.get("telecom_connectivity"):
                        vd.telecom_connectivity = r["telecom_connectivity"]
                    vd.source = r["_etl_source"]
                    updated += 1
                else:
                    db.add(VillageDemographics(
                        village_code=vc,
                        population=r["population"],
                        children_under_5=r["children_under_5"],
                        elderly_population=r["elderly_population"],
                        literacy_rate=r["literacy_rate"],
                        road_access=r.get("road_access"),
                        drinking_water_access=r.get("drinking_water_access"),
                        electricity_access=r.get("electricity_access"),
                        telecom_connectivity=r.get("telecom_connectivity"),
                        source=r["_etl_source"],
                    ))
                    inserted += 1
                affected_villages.add(vc)

        elif dataset_key == "village_accessibility":
            for r in records:
                vc = r["village_code"]
                va = db.query(VillageAccessibility).filter(VillageAccessibility.village_code == vc).first()
                if va:
                    va.distance_to_phc_km = r["distance_to_phc_km"]
                    va.travel_time_to_phc_minutes = r["travel_time_to_phc_minutes"]
                    if r.get("nearest_phc_id"):
                        va.nearest_phc_id = r["nearest_phc_id"]
                    if r.get("road_type"):
                        va.road_type = r["road_type"]
                    if r.get("flood_prone_indicator"):
                        va.flood_prone_indicator = r["flood_prone_indicator"]
                    va.source = r["_etl_source"]
                    updated += 1
                else:
                    db.add(VillageAccessibility(
                        village_code=vc,
                        nearest_phc_id=r.get("nearest_phc_id"),
                        distance_to_phc_km=r["distance_to_phc_km"],
                        travel_time_to_phc_minutes=r["travel_time_to_phc_minutes"],
                        road_type=r.get("road_type"),
                        flood_prone_indicator=r.get("flood_prone_indicator"),
                        source=r["_etl_source"],
                    ))
                    inserted += 1
                affected_villages.add(vc)

        elif dataset_key == "health_indicators":
            for r in records:
                dc = r["district_code"]
                hi = db.query(HealthIndicators).filter(HealthIndicators.district_code == dc).first()
                if hi:
                    hi.immunization_coverage = r["immunization_coverage"]
                    hi.anc_coverage = r["anc_coverage"]
                    hi.institutional_delivery = r["institutional_delivery"]
                    hi.source = r["_etl_source"]
                    updated += 1
                else:
                    db.add(HealthIndicators(
                        geographic_level="District",
                        geographic_code=dc,
                        geographic_name=f"District {dc}",
                        district_code=dc,
                        reporting_period=r["_etl_date"][:7],
                        immunization_coverage=r["immunization_coverage"],
                        anc_coverage=r["anc_coverage"],
                        institutional_delivery=r["institutional_delivery"],
                        source=r["_etl_source"],
                    ))
                    inserted += 1
                affected_districts.add(dc)

        hist = DataImportHistory(
            dataset_key=dataset_key,
            filename=filename,
            uploaded_by=uploaded_by,
            user_role=user_role,
            status="COMMITTED",
            rows_total=total_rows,
            rows_inserted=inserted,
            rows_updated=updated,
            rows_rejected=0,
            validation_errors_json="[]",
            backup_snapshot=backup_path,
        )
        db.add(hist)
        db.commit()
        db.refresh(hist)
    except Exception:
        db.rollback()
        raise

    rescored = rescore_affected_villages(db, affected_villages, affected_districts) if rescore else 0
    return inserted, updated, rescored, backup_path, hist.id
