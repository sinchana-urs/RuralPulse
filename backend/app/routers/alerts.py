from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.core.rbac import (
    ALERT_ACTION_ROLES,
    ALL_ROLES,
    STATEWIDE_ROLES,
    get_client_ip,
    require_roles,
    resolve_jurisdiction_scope,
    verify_record_jurisdiction,
)
from app.database import get_db
from app.models.domain import Alert, LGDVillage, User
from app.models.schemas import AlertActionRequest, AlertResponse
from app.services.audit_service import AuditLogger
from app.services.weather_sync import sync_live_open_meteo_weather

router = APIRouter(prefix="/alerts", tags=["Intelligent Alerts"])


@router.get("", response_model=List[AlertResponse])
def get_alerts(
    request: Request,
    district_code: Optional[int] = None,
    taluk_code: Optional[int] = None,
    status: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    eff_dist, eff_taluk = resolve_jurisdiction_scope(current_user, district_code, taluk_code, db=db, request=request)

    query = db.query(Alert, LGDVillage).outerjoin(LGDVillage, Alert.village_code == LGDVillage.village_code)
    if eff_dist is not None:
        query = query.filter(Alert.district_code == eff_dist)
    if eff_taluk is not None:
        query = query.filter(LGDVillage.taluk_code == eff_taluk)
    if status:
        query = query.filter(Alert.status == status.upper())
    if severity:
        query = query.filter(Alert.severity == severity.upper())

    results = query.order_by(Alert.id.desc()).limit(limit).all()

    return [
        AlertResponse(
            id=a.id,
            village_code=a.village_code,
            village_name=v.village_name if v else None,
            district_code=a.district_code,
            district_name=v.district_name if v else "Karnataka District",
            alert_type=a.alert_type,
            title=a.title,
            description=a.description,
            severity=a.severity,
            status=a.status,
            assigned_to=a.assigned_to,
            recommended_action=a.recommended_action,
            created_at=a.created_at,
        )
        for a, v in results
    ]


@router.post("/{id}/action", response_model=AlertResponse)
def handle_alert_action(
    id: int,
    action_req: AlertActionRequest,
    request: Request,
    current_user: User = Depends(require_roles(ALERT_ACTION_ROLES)),
    db: Session = Depends(get_db),
):
    alert = db.query(Alert).filter(Alert.id == id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    v = db.query(LGDVillage).filter(LGDVillage.village_code == alert.village_code).first() if alert.village_code else None
    verify_record_jurisdiction(
        current_user=current_user,
        record_district_code=alert.district_code,
        record_taluk_code=v.taluk_code if v else None,
        db=db,
        request=request,
        resource_label=f"ALERT_{alert.id}",
    )

    act = action_req.action.strip().upper()
    if act not in ("ACKNOWLEDGE", "ASSIGN", "RESOLVE", "ESCALATE"):
        raise HTTPException(status_code=400, detail="Invalid alert action.")

    if alert.status == "RESOLVED" and act in ("ACKNOWLEDGE", "ASSIGN", "ESCALATE"):
        raise HTTPException(status_code=400, detail="Resolved alerts cannot transition back to active workflow states.")

    prev_status = alert.status
    if act == "ACKNOWLEDGE":
        alert.status = "ACKNOWLEDGED"
        alert.acknowledged_at = datetime.now(timezone.utc).replace(tzinfo=None)
    elif act == "ASSIGN":
        alert.status = "ASSIGNED"
        alert.assigned_to = action_req.assigned_to or current_user.full_name
    elif act == "RESOLVE":
        alert.status = "RESOLVED"
        alert.resolved_at = datetime.now(timezone.utc).replace(tzinfo=None)
    elif act == "ESCALATE":
        alert.status = "ESCALATED"
        alert.severity = "CRITICAL"

    db.commit()
    db.refresh(alert)

    AuditLogger.log_action(
        db=db,
        user_id=current_user.email,
        user_role=current_user.role,
        action=f"ALERT_{act}",
        resource=f"ALERT_{alert.id}",
        target_record=f"VILLAGE_{alert.village_code}" if alert.village_code else f"DISTRICT_{alert.district_code}",
        outcome="SUCCESS",
        previous_values={"status": prev_status},
        new_values={"status": alert.status, "assigned_to": alert.assigned_to},
        ip_address=get_client_ip(request),
        request_method=request.method,
        request_path=request.url.path,
    )

    return AlertResponse(
        id=alert.id,
        village_code=alert.village_code,
        village_name=v.village_name if v else None,
        district_code=alert.district_code,
        district_name=v.district_name if v else "Karnataka District",
        alert_type=alert.alert_type,
        title=alert.title,
        description=alert.description,
        severity=alert.severity,
        status=alert.status,
        assigned_to=alert.assigned_to,
        recommended_action=alert.recommended_action,
        created_at=alert.created_at,
    )


@router.post("/sync-live-weather", tags=["Intelligent Alerts"])
def trigger_live_weather_sync(
    request: Request,
    current_user: User = Depends(require_roles(STATEWIDE_ROLES)),
    db: Session = Depends(get_db),
):
    """
    Triggers public Open-Meteo weather telemetry sync (IMD proxy) across 31 Karnataka districts.
    """
    res = sync_live_open_meteo_weather(db)
    AuditLogger.log_action(
        db=db,
        user_id=current_user.email,
        user_role=current_user.role,
        action="WEATHER_PROXY_SYNC",
        resource="WEATHER_HAZARDS",
        outcome="SUCCESS" if res.get("status") == "SUCCESS" else "FAILURE",
        details=res,
        ip_address=get_client_ip(request),
        request_method=request.method,
        request_path=request.url.path,
    )
    return res
