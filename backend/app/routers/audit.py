from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.rbac import AUDIT_VIEW_ROLES, require_roles
from app.database import get_db
from app.models.domain import AuditLog, User
from app.services.audit_service import AuditLogger

router = APIRouter(prefix="/audit", tags=["Tamper-Resistant Audit Log"])


@router.get("/logs")
def get_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    action: str | None = None,
    current_user: User = Depends(require_roles(AUDIT_VIEW_ROLES)),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog)
    if action:
        q = q.filter(AuditLog.action == action.upper())
    logs = q.order_by(AuditLog.id.desc()).limit(limit).all()
    return [
        {
            "id": log.id,
            "timestamp": log.timestamp.isoformat(),
            "user_id": log.user_id,
            "user_role": log.user_role,
            "action": log.action,
            "resource": log.resource,
            "target_record": log.target_record,
            "outcome": log.outcome or "SUCCESS",
            "details": log.details_json,
            "previous_values": log.previous_values_json,
            "new_values": log.new_values_json,
            "ip_address": log.ip_address,
            "prev_hash": log.prev_hash,
            "log_hash": log.log_hash,
        }
        for log in logs
    ]


@router.get("/verify")
def verify_audit_integrity(
    current_user: User = Depends(require_roles(AUDIT_VIEW_ROLES)),
    db: Session = Depends(get_db),
):
    """Verifies SHA-256 chain continuity across persisted audit log records."""
    return AuditLogger.verify_chain(db)
