from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.rbac import (
    MMU_DISPATCH_ROLES,
    MMU_EXECUTION_ROLES,
    OPERATIONAL_READ_ROLES,
    STATEWIDE_ROLES,
    get_client_ip,
    require_roles,
    resolve_jurisdiction_scope,
    verify_record_jurisdiction,
)
from app.database import get_db
from app.models.domain import AIRecommendation, LGDVillage, MMUMission, MMUOperation, User
from app.models.schemas import (
    MMUMissionCreateRequest,
    MMUMissionResponse,
    MMUMissionStatusUpdateRequest,
    MMUResponse,
)
from app.services.audit_service import AuditLogger

router = APIRouter(prefix="/mmus", tags=["MMU Fleet & Missions"])

VALID_MISSION_STATUSES = ("ASSIGNED", "DISPATCHED", "IN_PROGRESS", "COMPLETED", "CANCELLED")
ALLOWED_TRANSITIONS = {
    "ASSIGNED": {"DISPATCHED", "IN_PROGRESS", "CANCELLED"},
    "DISPATCHED": {"IN_PROGRESS", "COMPLETED", "CANCELLED"},
    "IN_PROGRESS": {"COMPLETED", "CANCELLED"},
    "COMPLETED": set(),
    "CANCELLED": set(),
}


def _to_mission_response(m: MMUMission, v: Optional[LGDVillage]) -> MMUMissionResponse:
    return MMUMissionResponse(
        id=m.id,
        mmu_id=m.mmu_id,
        village_code=m.village_code,
        village_name=v.village_name if v else None,
        district_code=m.district_code or (v.district_code if v else None),
        taluk_code=m.taluk_code or (v.taluk_code if v else None),
        recommendation_id=m.recommendation_id,
        mission_name=m.mission_name,
        scheduled_date=m.scheduled_date,
        status=m.status,
        priority=m.priority,
        beneficiaries_targeted=m.beneficiaries_targeted,
        beneficiaries_served=m.beneficiaries_served,
        clinical_notes=m.clinical_notes,
        outcome_summary=m.outcome_summary,
        assigned_by=m.assigned_by,
        updated_by=m.updated_by,
        created_at=m.created_at,
        dispatched_at=m.dispatched_at,
        started_at=m.started_at,
        completed_at=m.completed_at,
    )


@router.get("", response_model=List[MMUResponse])
def get_mmu_fleet(
    request: Request,
    district_code: Optional[int] = None,
    current_user: User = Depends(require_roles((*OPERATIONAL_READ_ROLES, *STATEWIDE_ROLES))),
    db: Session = Depends(get_db),
):
    eff_dist, _ = resolve_jurisdiction_scope(current_user, district_code, None, db=db, request=request)
    query = db.query(MMUOperation)
    if eff_dist is not None:
        query = query.filter(MMUOperation.district_code == eff_dist)
    results = query.all()
    return [
        MMUResponse(
            id=m.id,
            mmu_id=m.mmu_id,
            mmu_name=m.mmu_name,
            district_code=m.district_code,
            taluk_code=m.taluk_code,
            status=m.status,
            assigned_area=m.assigned_area,
            available_from=m.available_from,
            data_status=m.data_status or "LIVE_GPS_PENDING_108_INTEGRATION",
        )
        for m in results
    ]


@router.get("/missions", response_model=List[MMUMissionResponse])
def get_mmu_missions(
    request: Request,
    district_code: Optional[int] = None,
    taluk_code: Optional[int] = None,
    current_user: User = Depends(require_roles((*OPERATIONAL_READ_ROLES, *STATEWIDE_ROLES))),
    db: Session = Depends(get_db),
):
    eff_dist, eff_taluk = resolve_jurisdiction_scope(current_user, district_code, taluk_code, db=db, request=request)
    query = db.query(MMUMission, LGDVillage).join(LGDVillage, MMUMission.village_code == LGDVillage.village_code)
    if eff_dist is not None:
        query = query.filter(LGDVillage.district_code == eff_dist)
    if eff_taluk is not None:
        query = query.filter(LGDVillage.taluk_code == eff_taluk)

    results = query.order_by(MMUMission.id.desc()).all()
    return [_to_mission_response(m, v) for m, v in results]


@router.post("/dispatch", response_model=MMUMissionResponse)
def dispatch_mmu(
    mission_req: MMUMissionCreateRequest,
    request: Request,
    current_user: User = Depends(require_roles(MMU_DISPATCH_ROLES)),
    db: Session = Depends(get_db),
):
    """
    Authorizes and assigns an MMU mission for a target village.
    Enforces separation of duties: MMU_COORDINATOR and SYS_ADMIN cannot self-approve dispatches.
    """
    v = db.query(LGDVillage).filter(LGDVillage.village_code == mission_req.village_code).first()
    if not v:
        raise HTTPException(status_code=404, detail=f"Village LGD code {mission_req.village_code} not found")

    verify_record_jurisdiction(
        current_user=current_user,
        record_district_code=v.district_code,
        record_taluk_code=v.taluk_code,
        db=db,
        request=request,
        resource_label=f"VILLAGE_{v.village_code}",
    )

    mmu_id_clean = (mission_req.mmu_id or "").strip()
    if not mmu_id_clean:
        raise HTTPException(status_code=400, detail="mmu_id is required.")

    registered_mmu = db.query(MMUOperation).filter(MMUOperation.mmu_id == mmu_id_clean).first()
    if registered_mmu and registered_mmu.district_code != v.district_code:
        raise HTTPException(
            status_code=403,
            detail=f"MMU '{mmu_id_clean}' is assigned to district {registered_mmu.district_code}, not village district {v.district_code}.",
        )

    linked_rec = None
    if mission_req.recommendation_id is not None:
        linked_rec = db.query(AIRecommendation).filter(AIRecommendation.id == mission_req.recommendation_id).first()
        if not linked_rec:
            raise HTTPException(status_code=404, detail="Linked recommendation not found")
        if linked_rec.village_code != mission_req.village_code:
            raise HTTPException(
                status_code=400,
                detail=f"Recommendation #{linked_rec.id} belongs to village {linked_rec.village_code}, not {mission_req.village_code}.",
            )
        if linked_rec.status not in ("APPROVED", "MODIFIED"):
            raise HTTPException(
                status_code=400,
                detail=f"Recommendation #{linked_rec.id} has status '{linked_rec.status}' and must be APPROVED or MODIFIED before MMU assignment.",
            )

    mission = MMUMission(
        mmu_id=mmu_id_clean,
        village_code=mission_req.village_code,
        district_code=v.district_code,
        taluk_code=v.taluk_code,
        recommendation_id=mission_req.recommendation_id,
        mission_name=mission_req.mission_name.strip(),
        scheduled_date=mission_req.scheduled_date,
        status="ASSIGNED",
        priority=mission_req.priority.upper(),
        beneficiaries_targeted=max(1, mission_req.beneficiaries_targeted),
        assigned_by=current_user.full_name,
        updated_by=current_user.email,
    )
    db.add(mission)
    db.commit()
    db.refresh(mission)

    if linked_rec:
        linked_rec.status = "ASSIGNED"
        linked_rec.mission_id = mission.id
        db.commit()

    AuditLogger.log_action(
        db=db,
        user_id=current_user.email,
        user_role=current_user.role,
        action="MMU_MISSION_ASSIGNED",
        resource=f"MMU_MISSION_{mission.id}",
        target_record=f"VILLAGE_{v.village_code}",
        outcome="SUCCESS",
        new_values={
            "mmu_id": mission.mmu_id,
            "village_code": mission.village_code,
            "status": mission.status,
            "scheduled_date": mission.scheduled_date,
            "recommendation_id": mission.recommendation_id,
        },
        ip_address=get_client_ip(request),
        request_method=request.method,
        request_path=request.url.path,
    )

    return _to_mission_response(mission, v)


@router.patch("/missions/{mission_id}/status", response_model=MMUMissionResponse)
def update_mission_status(
    mission_id: int,
    status_req: MMUMissionStatusUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles(MMU_EXECUTION_ROLES)),
    db: Session = Depends(get_db),
):
    """
    Transitions an authorized MMU mission through its field lifecycle:
    ASSIGNED -> DISPATCHED -> IN_PROGRESS -> COMPLETED / CANCELLED
    """
    mission = db.query(MMUMission).filter(MMUMission.id == mission_id).first()
    if not mission:
        raise HTTPException(status_code=404, detail="MMU mission not found")

    v = db.query(LGDVillage).filter(LGDVillage.village_code == mission.village_code).first()
    verify_record_jurisdiction(
        current_user=current_user,
        record_district_code=v.district_code if v else mission.district_code,
        record_taluk_code=v.taluk_code if v else mission.taluk_code,
        db=db,
        request=request,
        resource_label=f"MMU_MISSION_{mission.id}",
    )

    next_status = status_req.status.strip().upper()
    if next_status not in VALID_MISSION_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status '{next_status}'.")

    current_status = (mission.status or "ASSIGNED").upper()
    # Map legacy 'SCHEDULED' status cleanly
    if current_status == "SCHEDULED":
        current_status = "ASSIGNED"

    if current_status in ("COMPLETED", "CANCELLED"):
        raise HTTPException(
            status_code=400,
            detail=f"Mission #{mission.id} is in terminal status '{current_status}' and cannot be modified.",
        )

    if next_status != current_status and next_status not in ALLOWED_TRANSITIONS.get(current_status, set()):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid workflow transition from '{current_status}' to '{next_status}'.",
        )

    prev_vals = {
        "status": mission.status,
        "beneficiaries_served": mission.beneficiaries_served,
        "clinical_notes": mission.clinical_notes,
    }

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    mission.status = next_status
    mission.updated_by = current_user.email
    mission.updated_at = now
    if status_req.beneficiaries_served is not None:
        mission.beneficiaries_served = max(0, status_req.beneficiaries_served)
    if status_req.clinical_notes is not None:
        mission.clinical_notes = status_req.clinical_notes
    if status_req.outcome_summary is not None:
        mission.outcome_summary = status_req.outcome_summary

    if next_status == "DISPATCHED" and not mission.dispatched_at:
        mission.dispatched_at = now
    elif next_status == "IN_PROGRESS" and not mission.started_at:
        mission.started_at = now
    elif next_status == "COMPLETED" and not mission.completed_at:
        mission.completed_at = now

    if mission.recommendation_id:
        rec = db.query(AIRecommendation).filter(AIRecommendation.id == mission.recommendation_id).first()
        if rec and next_status in ("DISPATCHED", "IN_PROGRESS", "COMPLETED", "CANCELLED"):
            rec.status = next_status

    db.commit()
    db.refresh(mission)

    AuditLogger.log_action(
        db=db,
        user_id=current_user.email,
        user_role=current_user.role,
        action=f"MMU_MISSION_{next_status}",
        resource=f"MMU_MISSION_{mission.id}",
        target_record=f"VILLAGE_{mission.village_code}",
        outcome="SUCCESS",
        previous_values=prev_vals,
        new_values={
            "status": mission.status,
            "beneficiaries_served": mission.beneficiaries_served,
            "outcome_summary": mission.outcome_summary,
        },
        ip_address=get_client_ip(request),
        request_method=request.method,
        request_path=request.url.path,
    )

    return _to_mission_response(mission, v)
