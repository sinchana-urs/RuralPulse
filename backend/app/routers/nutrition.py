from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional

from app.database import get_db
from app.models.domain import AnganwadiNutrition, LGDVillage, User
from app.core.rbac import OPERATIONAL_READ_ROLES, STATEWIDE_ROLES, require_roles, resolve_jurisdiction_scope

router = APIRouter(prefix="/nutrition", tags=["Poshan & Anganwadi Nutrition"])


@router.get("/summary")
def get_nutrition_summary(
    request: Request,
    district_code: Optional[int] = None,
    taluk_code: Optional[int] = None,
    current_user: User = Depends(require_roles((*OPERATIONAL_READ_ROLES, *STATEWIDE_ROLES))),
    db: Session = Depends(get_db),
):
    eff_dist, eff_taluk = resolve_jurisdiction_scope(current_user, district_code, taluk_code, db=db, request=request)

    query = db.query(
        func.count(AnganwadiNutrition.anganwadi_id).label("centers"),
        func.coalesce(func.sum(AnganwadiNutrition.children_registered), 0).label("registered"),
        func.coalesce(func.sum(AnganwadiNutrition.children_screened), 0).label("screened"),
        func.coalesce(func.sum(AnganwadiNutrition.sam_cases), 0).label("sam"),
        func.coalesce(func.sum(AnganwadiNutrition.mam_cases), 0).label("mam"),
    )
    if eff_dist is not None:
        query = query.filter(AnganwadiNutrition.district_code == eff_dist)
    if eff_taluk is not None:
        query = query.filter(AnganwadiNutrition.taluk_code == eff_taluk)

    row = query.first()

    # Fetch priority centers ordered by SAM + MAM burden
    centers_q = (
        db.query(AnganwadiNutrition, LGDVillage)
        .outerjoin(LGDVillage, AnganwadiNutrition.village_code == LGDVillage.village_code)
    )
    if eff_dist is not None:
        centers_q = centers_q.filter(AnganwadiNutrition.district_code == eff_dist)
    if eff_taluk is not None:
        centers_q = centers_q.filter(AnganwadiNutrition.taluk_code == eff_taluk)

    centers = (
        centers_q.order_by((AnganwadiNutrition.sam_cases * 3 + AnganwadiNutrition.mam_cases).desc())
        .limit(50)
        .all()
    )

    return {
        "district_code": eff_dist,
        "taluk_code": eff_taluk,
        "total_centers": int(row.centers or 0),
        "children_registered": int(row.registered or 0),
        "children_screened": int(row.screened or 0),
        "sam_cases": int(row.sam or 0),
        "mam_cases": int(row.mam or 0),
        "data_source": "Baseline Table `anganwadi_nutrition` (Poshan Tracker integration pending WCD API approval)",
        "centers": [
            {
                "anganwadi_id": a.anganwadi_id,
                "anganwadi_name": a.anganwadi_name,
                "village_code": a.village_code,
                "village_name": v.village_name if v else f"Village {a.village_code}",
                "district_name": v.district_name if v else None,
                "taluk_name": v.taluk_name if v else None,
                "children_registered": a.children_registered,
                "children_screened": a.children_screened,
                "sam_cases": a.sam_cases,
                "mam_cases": a.mam_cases,
                "worker_available": a.worker_available,
                "last_inspection_date": a.last_inspection_date,
            }
            for a, v in centers
        ],
    }
