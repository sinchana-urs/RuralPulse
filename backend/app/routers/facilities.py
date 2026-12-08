from typing import Optional
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.rbac import ALL_ROLES, require_roles, resolve_jurisdiction_scope
from app.database import get_db
from app.models.domain import HealthFacility, User

router = APIRouter(prefix="/facilities", tags=["Health Facilities"])


@router.get("")
def get_facilities(
    request: Request,
    district_code: Optional[int] = None,
    taluk_code: Optional[int] = None,
    facility_type: Optional[str] = None,
    limit: int = Query(200, ge=1, le=800),
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    eff_dist, eff_taluk = resolve_jurisdiction_scope(current_user, district_code, taluk_code, db=db, request=request)

    query = db.query(HealthFacility)
    if eff_dist is not None:
        query = query.filter(HealthFacility.district_code == eff_dist)
    if eff_taluk is not None:
        query = query.filter(HealthFacility.taluk_code == eff_taluk)
    if current_user.role == "PHC_MO" and current_user.facility_id:
        query = query.filter(HealthFacility.facility_id == current_user.facility_id)
    if facility_type:
        query = query.filter(HealthFacility.facility_type == facility_type.upper())

    results = query.limit(limit).all()
    return [
        {
            "facility_id": f.facility_id,
            "facility_name": f.facility_name,
            "facility_type": f.facility_type,
            "sub_centre_or_phc_or_chc": f.sub_centre_or_phc_or_chc,
            "district_code": f.district_code,
            "taluk_code": f.taluk_code,
            "village_code": f.village_code,
            "latitude": f.latitude,
            "longitude": f.longitude,
            "beds": f.beds,
            "doctors_sanctioned": f.doctors_sanctioned,
            "doctors_in_position": f.doctors_in_position,
            "nurses_sanctioned": f.nurses_sanctioned,
            "nurses_in_position": f.nurses_in_position,
            "anm_available": f.anm_available,
            "facility_status": f.facility_status,
            "source": f.source,
            "source_date": f.source_date,
        }
        for f in results
    ]
