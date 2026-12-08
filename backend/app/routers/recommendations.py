from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.core.rbac import (
    CLINICAL_APPROVAL_ROLES,
    OPERATIONAL_READ_ROLES,
    STATEWIDE_ROLES,
    get_client_ip,
    require_roles,
    resolve_jurisdiction_scope,
    verify_record_jurisdiction,
)
from app.database import get_db
from app.models.domain import AIRecommendation, LGDVillage, User
from app.models.schemas import RecommendationResponse, RecommendationReviewRequest
from app.services.audit_service import AuditLogger
from app.services.recommendation_engine import RecommendationEngine

router = APIRouter(prefix="/recommendations", tags=["Human-in-the-Loop Recommendations"])


def _to_rec_response(rec: AIRecommendation, v: Optional[LGDVillage]) -> RecommendationResponse:
    return RecommendationResponse(
        id=rec.id,
        village_code=rec.village_code,
        village_name=v.village_name if v else None,
        district_code=v.district_code if v else None,
        taluk_code=v.taluk_code if v else None,
        action=rec.action,
        reason=rec.reason,
        priority=rec.priority,
        expected_impact=rec.expected_impact,
        required_resources=rec.required_resources,
        suggested_deadline=rec.suggested_deadline,
        confidence=rec.confidence,
        status=rec.status,
        source=rec.source or "DETERMINISTIC_RULES_V2",
        modified_action=rec.modified_action,
        modified_resources=rec.modified_resources,
        approved_by=rec.approved_by,
        approved_at=rec.approved_at,
        rejection_reason=rec.rejection_reason,
        mission_id=rec.mission_id,
    )


@router.get("/engine-status")
def get_ai_engine_status(current_user: User = Depends(require_roles((*OPERATIONAL_READ_ROLES, *STATEWIDE_ROLES)))):
    """Exposes honest availability of external LLM APIs vs deterministic rule engine fallback."""
    return RecommendationEngine.get_engine_status()


@router.get("", response_model=List[RecommendationResponse])
def get_recommendations(
    request: Request,
    district_code: Optional[int] = None,
    taluk_code: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
    current_user: User = Depends(require_roles((*OPERATIONAL_READ_ROLES, *STATEWIDE_ROLES))),
    db: Session = Depends(get_db),
):
    eff_dist, eff_taluk = resolve_jurisdiction_scope(current_user, district_code, taluk_code, db=db, request=request)

    query = db.query(AIRecommendation, LGDVillage).join(LGDVillage, AIRecommendation.village_code == LGDVillage.village_code)
    if eff_dist is not None:
        query = query.filter(LGDVillage.district_code == eff_dist)
    if eff_taluk is not None:
        query = query.filter(LGDVillage.taluk_code == eff_taluk)
    if status:
        query = query.filter(AIRecommendation.status == status.upper())

    results = query.order_by(AIRecommendation.id.desc()).limit(limit).all()
    return [_to_rec_response(rec, v) for rec, v in results]


@router.post("/{id}/review", response_model=RecommendationResponse)
def review_recommendation(
    id: int,
    review_req: RecommendationReviewRequest,
    request: Request,
    current_user: User = Depends(require_roles(CLINICAL_APPROVAL_ROLES)),
    db: Session = Depends(get_db),
):
    """
    Human-in-the-loop officer authorization endpoint.
    MMU_COORDINATOR, PHC_MO, and SYS_ADMIN are forbidden from approving/rejecting.
    """
    rec = db.query(AIRecommendation).filter(AIRecommendation.id == id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")

    v = db.query(LGDVillage).filter(LGDVillage.village_code == rec.village_code).first()
    verify_record_jurisdiction(
        current_user=current_user,
        record_district_code=v.district_code if v else None,
        record_taluk_code=v.taluk_code if v else None,
        db=db,
        request=request,
        resource_label=f"AI_RECOMMENDATION_{rec.id}",
    )

    new_status = review_req.status.strip().upper()
    if new_status not in ("APPROVED", "REJECTED", "MODIFIED", "PENDING_REVIEW"):
        raise HTTPException(status_code=400, detail="Invalid review status. Must be APPROVED, REJECTED, or MODIFIED.")

    prev_vals = {
        "status": rec.status,
        "action": rec.action,
        "required_resources": rec.required_resources,
    }

    rec.status = new_status
    rec.approved_by = current_user.full_name
    rec.approved_at = datetime.now(timezone.utc).replace(tzinfo=None)
    if review_req.notes:
        rec.rejection_reason = review_req.notes
    if new_status == "MODIFIED":
        if review_req.modified_action:
            rec.modified_action = review_req.modified_action.strip()
            rec.action = rec.modified_action
        if review_req.modified_resources:
            rec.modified_resources = review_req.modified_resources.strip()
            rec.required_resources = rec.modified_resources

    db.commit()
    db.refresh(rec)

    AuditLogger.log_action(
        db=db,
        user_id=current_user.email,
        user_role=current_user.role,
        action=f"RECOMMENDATION_{new_status}",
        resource=f"AI_RECOMMENDATION_{rec.id}",
        target_record=f"VILLAGE_{rec.village_code}",
        outcome="SUCCESS",
        previous_values=prev_vals,
        new_values={
            "status": rec.status,
            "action": rec.action,
            "required_resources": rec.required_resources,
            "notes": review_req.notes,
        },
        ip_address=get_client_ip(request),
        request_method=request.method,
        request_path=request.url.path,
    )

    return _to_rec_response(rec, v)
