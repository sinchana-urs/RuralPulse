import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.core.rbac import (
    ALL_ROLES,
    require_roles,
    resolve_jurisdiction_scope,
    verify_record_jurisdiction,
)
from app.database import get_db
from app.models.domain import (
    AnganwadiNutrition,
    HealthFacility,
    HealthIndicators,
    LGDVillage,
    User,
    VillageAccessibility,
    VillageDemographics,
    VulnerabilityScore,
    WeatherHazard,
)
from app.models.schemas import (
    DistrictSummary,
    TalukSummary,
    VillageListItem,
    VillageProfileResponse,
)
from app.services.phc_matcher import PHCMatchIndex
from app.services.scoring_engine import build_classification_reason, expand_all_dimensions

router = APIRouter(prefix="/geography", tags=["Geography & Villages"])


@router.get("/districts", response_model=List[DistrictSummary])
def get_districts(
    request: Request,
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    eff_dist, _ = resolve_jurisdiction_scope(current_user, None, None, db=db, request=request)
    query = (
        db.query(
            LGDVillage.district_code,
            LGDVillage.district_name,
            func.count(LGDVillage.village_code).label("total_villages"),
            func.avg(VulnerabilityScore.score).label("avg_score"),
            func.sum(case((VulnerabilityScore.risk_level == "CRITICAL", 1), else_=0)).label("critical_risk"),
            func.sum(case((VulnerabilityScore.risk_level.in_(["HIGH", "CRITICAL"]), 1), else_=0)).label("high_risk"),
            func.sum(case((VulnerabilityScore.risk_level == "MEDIUM", 1), else_=0)).label("medium_risk"),
            func.sum(case((VulnerabilityScore.risk_level == "LOW", 1), else_=0)).label("low_risk"),
        )
        .outerjoin(VulnerabilityScore, LGDVillage.village_code == VulnerabilityScore.village_code)
    )
    if eff_dist is not None:
        query = query.filter(LGDVillage.district_code == eff_dist)

    results = (
        query.group_by(LGDVillage.district_code, LGDVillage.district_name)
        .order_by(LGDVillage.district_name)
        .all()
    )

    return [
        DistrictSummary(
            district_code=r.district_code,
            district_name=r.district_name,
            total_villages=r.total_villages or 0,
            high_risk_villages=r.high_risk or 0,
            critical_villages=r.critical_risk or 0,
            medium_risk_villages=r.medium_risk or 0,
            low_risk_villages=r.low_risk or 0,
            avg_vulnerability_score=round(r.avg_score or 0.0, 1),
        )
        for r in results
    ]


@router.get("/taluks", response_model=List[TalukSummary])
def get_taluks(
    request: Request,
    district_code: Optional[int] = None,
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    eff_dist, eff_taluk = resolve_jurisdiction_scope(current_user, district_code, None, db=db, request=request)
    query = (
        db.query(
            LGDVillage.taluk_code,
            LGDVillage.taluk_name,
            LGDVillage.district_code,
            func.count(LGDVillage.village_code).label("total_villages"),
            func.avg(VulnerabilityScore.score).label("avg_score"),
            func.sum(case((VulnerabilityScore.risk_level == "CRITICAL", 1), else_=0)).label("critical_risk"),
            func.sum(case((VulnerabilityScore.risk_level.in_(["HIGH", "CRITICAL"]), 1), else_=0)).label("high_risk"),
        )
        .outerjoin(VulnerabilityScore, LGDVillage.village_code == VulnerabilityScore.village_code)
    )
    if eff_dist is not None:
        query = query.filter(LGDVillage.district_code == eff_dist)
    if eff_taluk is not None:
        query = query.filter(LGDVillage.taluk_code == eff_taluk)

    results = (
        query.group_by(LGDVillage.taluk_code, LGDVillage.taluk_name, LGDVillage.district_code)
        .order_by(LGDVillage.taluk_name)
        .all()
    )

    return [
        TalukSummary(
            taluk_code=r.taluk_code,
            taluk_name=r.taluk_name,
            district_code=r.district_code,
            total_villages=r.total_villages or 0,
            high_risk_villages=r.high_risk or 0,
            critical_villages=r.critical_risk or 0,
            avg_vulnerability_score=round(r.avg_score or 0.0, 1),
        )
        for r in results
    ]


@router.get("/clusters")
def get_geographic_clusters(
    request: Request,
    level: str = Query("district", pattern="^(district|taluk)$"),
    district_code: Optional[int] = None,
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    """
    Aggregates all 30,771 villages into district or taluk cluster centroids for
    performant statewide GIS map visualization without streaming 30k DOM points.
    """
    eff_dist, eff_taluk = resolve_jurisdiction_scope(current_user, district_code, None, db=db, request=request)

    if level == "taluk" or eff_dist is not None:
        group_cols = [
            LGDVillage.taluk_code,
            LGDVillage.taluk_name,
            LGDVillage.district_code,
            LGDVillage.district_name,
        ]
        cluster_type = "taluk"
    else:
        group_cols = [
            LGDVillage.district_code,
            LGDVillage.district_name,
        ]
        cluster_type = "district"

    query = (
        db.query(
            *group_cols,
            func.count(LGDVillage.village_code).label("village_count"),
            func.avg(LGDVillage.latitude).label("lat"),
            func.avg(LGDVillage.longitude).label("lng"),
            func.avg(VulnerabilityScore.score).label("avg_score"),
            func.sum(case((VulnerabilityScore.risk_level == "CRITICAL", 1), else_=0)).label("critical_count"),
            func.sum(case((VulnerabilityScore.risk_level == "HIGH", 1), else_=0)).label("high_count"),
        )
        .outerjoin(VulnerabilityScore, LGDVillage.village_code == VulnerabilityScore.village_code)
        .filter(LGDVillage.latitude.isnot(None), LGDVillage.longitude.isnot(None))
    )
    if eff_dist is not None:
        query = query.filter(LGDVillage.district_code == eff_dist)
    if eff_taluk is not None:
        query = query.filter(LGDVillage.taluk_code == eff_taluk)

    rows = query.group_by(*group_cols).all()
    clusters = []
    for r in rows:
        item = {
            "cluster_type": cluster_type,
            "district_code": r.district_code,
            "district_name": r.district_name,
            "village_count": int(r.village_count or 0),
            "latitude": round(float(r.lat), 5) if r.lat else None,
            "longitude": round(float(r.lng), 5) if r.lng else None,
            "avg_vulnerability_score": round(float(r.avg_score or 0.0), 1),
            "critical_villages": int(r.critical_count or 0),
            "high_villages": int(r.high_count or 0),
        }
        if cluster_type == "taluk":
            item["taluk_code"] = r.taluk_code
            item["taluk_name"] = r.taluk_name
        clusters.append(item)

    return {"level": cluster_type, "total_clusters": len(clusters), "clusters": clusters}


@router.get("/villages", response_model=List[VillageListItem])
def get_villages(
    request: Request,
    district_code: Optional[int] = None,
    taluk_code: Optional[int] = None,
    risk_level: Optional[str] = None,
    search: Optional[str] = None,
    min_score: Optional[float] = None,
    min_lat: Optional[float] = None,
    max_lat: Optional[float] = None,
    min_lng: Optional[float] = None,
    max_lng: Optional[float] = None,
    limit: int = Query(50, ge=1, le=3000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    eff_dist, eff_taluk = resolve_jurisdiction_scope(current_user, district_code, taluk_code, db=db, request=request)

    query = (
        db.query(
            LGDVillage.village_code,
            LGDVillage.village_name,
            LGDVillage.district_code,
            LGDVillage.district_name,
            LGDVillage.taluk_code,
            LGDVillage.taluk_name,
            LGDVillage.latitude,
            LGDVillage.longitude,
            LGDVillage.coordinate_precision,
            VillageDemographics.population,
            VulnerabilityScore.score,
            VulnerabilityScore.risk_level,
            VulnerabilityScore.healthcare_access_subscore,
            VulnerabilityScore.nutrition_subscore,
            VulnerabilityScore.environmental_subscore,
        )
        .outerjoin(VillageDemographics, LGDVillage.village_code == VillageDemographics.village_code)
        .outerjoin(VulnerabilityScore, LGDVillage.village_code == VulnerabilityScore.village_code)
    )

    if eff_dist is not None:
        query = query.filter(LGDVillage.district_code == eff_dist)
    if eff_taluk is not None:
        query = query.filter(LGDVillage.taluk_code == eff_taluk)
    if risk_level:
        query = query.filter(VulnerabilityScore.risk_level == risk_level.upper())
    if min_score is not None:
        query = query.filter(VulnerabilityScore.score >= min_score)
    if search:
        query = query.filter(LGDVillage.village_name.ilike(f"%{search.strip()}%"))
    if min_lat is not None and max_lat is not None and min_lng is not None and max_lng is not None:
        query = query.filter(
            LGDVillage.latitude >= min_lat,
            LGDVillage.latitude <= max_lat,
            LGDVillage.longitude >= min_lng,
            LGDVillage.longitude <= max_lng,
        )

    results = query.order_by(VulnerabilityScore.score.desc()).offset(offset).limit(limit).all()

    return [
        VillageListItem(
            village_code=r.village_code,
            village_name=r.village_name,
            district_code=r.district_code,
            district_name=r.district_name,
            taluk_code=r.taluk_code,
            taluk_name=r.taluk_name,
            population=r.population or 0,
            vulnerability_score=r.score or 0.0,
            risk_level=r.risk_level or "LOW",
            latitude=r.latitude,
            longitude=r.longitude,
            coordinate_precision=r.coordinate_precision,
            healthcare_access_subscore=r.healthcare_access_subscore,
            nutrition_subscore=r.nutrition_subscore,
            environmental_subscore=r.environmental_subscore,
        )
        for r in results
    ]


@router.get("/villages/{village_code}", response_model=VillageProfileResponse)
def get_village_profile(
    village_code: int,
    request: Request,
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    v = db.query(LGDVillage).filter(LGDVillage.village_code == village_code).first()
    if not v:
        raise HTTPException(status_code=404, detail=f"Village LGD code {village_code} not found.")

    verify_record_jurisdiction(
        current_user=current_user,
        record_district_code=v.district_code,
        record_taluk_code=v.taluk_code,
        db=db,
        request=request,
        resource_label=f"VILLAGE_{village_code}",
    )

    demo = db.query(VillageDemographics).filter(VillageDemographics.village_code == village_code).first()
    score = db.query(VulnerabilityScore).filter(VulnerabilityScore.village_code == village_code).first()
    acc = db.query(VillageAccessibility).filter(VillageAccessibility.village_code == village_code).first()
    ang = db.query(AnganwadiNutrition).filter(AnganwadiNutrition.village_code == village_code).first()
    ind = db.query(HealthIndicators).filter(HealthIndicators.district_code == v.district_code).first()
    wx = db.query(WeatherHazard).filter(WeatherHazard.district_code == v.district_code).first()

    # Defensible deterministic PHC matching (never returns cross-district modulo collisions as verified matches)
    dist_facilities = db.query(HealthFacility).filter(HealthFacility.district_code == v.district_code).all()
    if acc and acc.nearest_phc_id:
        direct_fac = db.query(HealthFacility).filter(HealthFacility.facility_id == acc.nearest_phc_id).first()
        if direct_fac and direct_fac.district_code != v.district_code:
            dist_facilities = dist_facilities + [direct_fac]
    phc_match = PHCMatchIndex(dist_facilities).resolve(
        acc.nearest_phc_id if acc else None,
        v.district_code,
        v.taluk_code,
    )
    nearest_phc_name = phc_match.facility.facility_name if phc_match.facility else None

    subscores = {}
    top_factors = []
    missing_dims = []
    if score and score.shap_json:
        try:
            subscores = json.loads(score.shap_json)
        except Exception:
            pass
    if score and score.top_contributing_factors_json:
        try:
            top_factors = json.loads(score.top_contributing_factors_json)
        except Exception:
            pass
    if score and score.missing_dimensions_json:
        try:
            missing_dims = json.loads(score.missing_dimensions_json)
        except Exception:
            pass

    all_dimensions = expand_all_dimensions(subscores, missing_dims, top_factors)
    v_score = score.score if score else 0.0
    v_risk = score.risk_level if score else "LOW"
    classification_reason = build_classification_reason(v_score, v_risk, all_dimensions, missing_dims)

    # Detect whether any loaded record for this village or district carries synthetic demo provenance
    provenance_sources = [
        demo.source if demo else None,
        acc.source if acc else None,
        ang.source if ang else None,
        ind.source if ind else None,
        wx.source if wx else None,
        phc_match.facility.source if phc_match.facility else None,
    ]
    is_synthetic = any("SYNTHETIC_DEMO" in str(src or "").upper() for src in provenance_sources)

    return VillageProfileResponse(
        village_code=v.village_code,
        village_name=v.village_name,
        district_code=v.district_code,
        district_name=v.district_name,
        taluk_code=v.taluk_code,
        taluk_name=v.taluk_name,
        gram_panchayat_name=v.gram_panchayat_name,
        latitude=v.latitude,
        longitude=v.longitude,
        coordinate_precision=v.coordinate_precision,
        population=demo.population if demo else 0,
        children_under_5=demo.children_under_5 if demo else 0,
        elderly_population=demo.elderly_population if demo else 0,
        literacy_rate=demo.literacy_rate if demo else 0.0,
        road_access=demo.road_access if demo else "Data Unavailable",
        drinking_water_access=demo.drinking_water_access if demo else "Data Unavailable",
        electricity_access=demo.electricity_access if demo else "Data Unavailable",
        telecom_connectivity=demo.telecom_connectivity if demo else "Data Unavailable",
        vulnerability_score=v_score,
        risk_level=v_risk,
        predicted_score_7d=score.predicted_score_7d if score else 0.0,
        scoring_version=score.scoring_version if (score and score.scoring_version) else "2.0.0",
        data_completeness_pct=score.data_completeness_pct if (score and score.data_completeness_pct is not None) else 100.0,
        missing_dimensions=missing_dims,
        subscores=subscores,
        top_contributing_factors=top_factors,
        all_dimensions=all_dimensions,
        classification_reason=classification_reason,
        nearest_phc_name=nearest_phc_name or "Facility Mapping Pending",
        phc_match_method=phc_match.method,
        phc_match_confidence=phc_match.confidence,
        distance_to_phc_km=acc.distance_to_phc_km if acc else None,
        travel_time_to_phc_minutes=acc.travel_time_to_phc_minutes if acc else None,
        flood_prone_indicator=acc.flood_prone_indicator if acc else "UNKNOWN",
        provenance_classification="SYNTHETIC_DEMO_RECORD" if is_synthetic else "LGD_VILLAGE_MASTER_AGGREGATE",
    )
