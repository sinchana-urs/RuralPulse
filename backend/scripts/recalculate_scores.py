import json
import os
import sys
import zlib
from datetime import datetime, timezone
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.db_migrations import run_migrations
from app.database import SessionLocal
from app.models.domain import (
    AnganwadiNutrition,
    HealthFacility,
    HealthIndicators,
    HealthServiceUtilization,
    LGDVillage,
    VillageAccessibility,
    VillageDemographics,
    VulnerabilityScore,
    WeatherHazard,
)
from app.services.geo_alignment import align_point_to_district
from app.services.scoring_engine import VulnerabilityScoringEngine

def run_rescore_and_geo_align():
    run_migrations()
    db = SessionLocal()
    try:
        print("1. Aligning village & facility coordinates strictly within true 31 Karnataka district bounds...")
        villages = db.query(LGDVillage).all()
        for v in villages:
            lat, lon, prec = align_point_to_district(
                v.district_code, v.taluk_code, v.village_code,
                v.latitude, v.longitude, v.coordinate_precision,
            )
            v.latitude = lat
            v.longitude = lon
            v.coordinate_precision = prec

        facilities = db.query(HealthFacility).all()
        for f in facilities:
            seed_val = f.village_code if f.village_code else zlib.crc32(str(f.facility_id or "").encode("utf-8")) % 1000000
            lat, lon, _ = align_point_to_district(
                f.district_code, f.taluk_code, seed_val,
                f.latitude, f.longitude,
            )
            f.latitude = lat
            f.longitude = lon
        db.commit()
        print(f"   Aligned {len(villages)} villages and {len(facilities)} facilities.")

        print("2. Indexing normalized datasets from SQLite...")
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
            for d in db.query(VillageDemographics).all()
        }
        acc_map = {
            a.village_code: {
                "nearest_phc_id": a.nearest_phc_id,
                "distance_to_phc_km": a.distance_to_phc_km,
                "travel_time_to_phc_minutes": a.travel_time_to_phc_minutes,
                "road_type": a.road_type,
                "flood_prone_indicator": a.flood_prone_indicator,
            }
            for a in db.query(VillageAccessibility).all()
        }
        ind_map = {
            i.district_code: {
                "anc_coverage": i.anc_coverage,
                "institutional_delivery": i.institutional_delivery,
                "immunization_coverage": i.immunization_coverage,
                "disease_indicators": i.disease_indicators,
            }
            for i in db.query(HealthIndicators).all()
        }
        ang_map = {
            a.village_code: {
                "children_screened": a.children_screened,
                "sam_cases": a.sam_cases,
                "mam_cases": a.mam_cases,
            }
            for a in db.query(AnganwadiNutrition).all()
        }
        wx_map = {
            w.district_code: {
                "rainfall": w.rainfall,
                "temperature": w.temperature,
                "heavy_rainfall_warning": w.heavy_rainfall_warning,
            }
            for w in db.query(WeatherHazard).all()
        }
        util_by_fac = {
            u.facility_id: {"opd": u.opd}
            for u in db.query(HealthServiceUtilization).all()
        }
        fac_res_map = {
            f.facility_id: {
                "doctors_sanctioned": f.doctors_sanctioned,
                "doctors_in_position": f.doctors_in_position,
                "nurses_sanctioned": f.nurses_sanctioned,
                "nurses_in_position": f.nurses_in_position,
            }
            for f in facilities
        }
        fac_by_dist = {}
        for f in facilities:
            fac_by_dist.setdefault(f.district_code, f.facility_id)

        print("3. Computing 10-Dimensional Vulnerability Index v2.0.0 across 30,771 villages...")
        db.query(VulnerabilityScore).delete()
        db.commit()

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        score_rows = []
        for v in villages:
            vc = v.village_code
            dc = v.district_code
            acc_row = acc_map.get(vc, {})
            phc_id = acc_row.get("nearest_phc_id") or fac_by_dist.get(dc)
            ind_row = ind_map.get(dc, {})

            res = VulnerabilityScoringEngine.compute_village_vulnerability_detailed(
                demographics=demo_map.get(vc),
                accessibility=acc_row,
                district_indicators=ind_row,
                anganwadi=ang_map.get(vc),
                weather=wx_map.get(dc),
                facility_utilization=util_by_fac.get(phc_id, {}),
                facility_resources=fac_res_map.get(phc_id, {}),
                historical_data={"disease_indicators": ind_row.get("disease_indicators")},
            )
            subs = res["subscores"]
            score_rows.append(VulnerabilityScore(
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
                calculated_at=now,
            ))

        db.bulk_save_objects(score_rows)
        db.commit()
        print(f"   Successfully re-scored {len(score_rows)} villages under Scoring Engine v2.0.0.")
    finally:
        db.close()


if __name__ == "__main__":
    run_rescore_and_geo_align()
