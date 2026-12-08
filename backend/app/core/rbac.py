from typing import Iterable, Optional, Tuple
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.domain import RevokedToken, User
from app.services.audit_service import AuditLogger
from app.services.auth_service import decode_access_token

ALL_ROLES = (
    "STATE_ADMIN",
    "STATE_HEALTH_OFFICER",
    "DHO",
    "THO",
    "PHC_MO",
    "MMU_COORDINATOR",
    "SYS_ADMIN",
)

STATEWIDE_ROLES = ("STATE_ADMIN", "STATE_HEALTH_OFFICER", "SYS_ADMIN")
CLINICAL_APPROVAL_ROLES = ("STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO")
OPERATIONAL_READ_ROLES = ("STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO", "PHC_MO", "MMU_COORDINATOR")
USER_ADMIN_ROLES = ("STATE_ADMIN", "SYS_ADMIN")
DATA_ADMIN_ROLES = ("SYS_ADMIN", "STATE_ADMIN")
AUDIT_VIEW_ROLES = ("SYS_ADMIN", "STATE_ADMIN")
ALERT_ACTION_ROLES = ("STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO", "PHC_MO", "MMU_COORDINATOR")
MMU_DISPATCH_ROLES = ("STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO")
MMU_EXECUTION_ROLES = ("MMU_COORDINATOR", "DHO", "THO", "STATE_HEALTH_OFFICER")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_client_ip(request: Optional[Request]) -> Optional[str]:
    if not request or not request.client:
        return None
    return request.client.host


def get_current_user(
    request: Request,
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    payload = decode_access_token(token)
    if not payload or "sub" not in payload or "jti" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    jti = payload["jti"]
    revoked = db.query(RevokedToken).filter(RevokedToken.jti == jti).first()
    if revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session token has been revoked. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    email = payload["sub"]
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user record not found.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account has been deactivated by administrator.",
        )

    return user


def require_roles(allowed_roles: Iterable[str]):
    allowed_set = set(allowed_roles)

    def _role_checker(
        request: Request,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        if current_user.role not in allowed_set:
            AuditLogger.log_action(
                db=db,
                user_id=current_user.email,
                user_role=current_user.role,
                action="PERMISSION_DENIED",
                resource=request.url.path,
                outcome="DENIED",
                details={"required_roles": sorted(allowed_set)},
                ip_address=get_client_ip(request),
                request_method=request.method,
                request_path=request.url.path,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' is not authorized to perform this action.",
            )
        return current_user

    return _role_checker


def resolve_jurisdiction_scope(
    current_user: User,
    requested_district_code: Optional[int] = None,
    requested_taluk_code: Optional[int] = None,
    db: Optional[Session] = None,
    request: Optional[Request] = None,
) -> Tuple[Optional[int], Optional[int]]:
    """
    Strictly enforces backend jurisdiction boundaries so scoped officials
    (DHO, THO, PHC_MO, MMU_COORDINATOR) cannot view or mutate records outside
    their assigned district or taluk by tampering with API parameters.
    """
    role = current_user.role

    if role in STATEWIDE_ROLES:
        return requested_district_code, requested_taluk_code

    # District-scoped roles (DHO, MMU_COORDINATOR)
    if role in ("DHO", "MMU_COORDINATOR"):
        assigned_dist = current_user.district_code
        if assigned_dist is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Jurisdiction violation: role {role} requires an assigned district.",
            )
        if requested_district_code is not None and requested_district_code != assigned_dist:
            if db:
                AuditLogger.log_action(
                    db=db,
                    user_id=current_user.email,
                    user_role=role,
                    action="CROSS_JURISDICTION_DENIED",
                    resource=f"DISTRICT_{requested_district_code}",
                    outcome="DENIED",
                    details={"assigned_district": assigned_dist, "requested_district": requested_district_code},
                    ip_address=get_client_ip(request),
                    request_method=request.method if request else None,
                    request_path=request.url.path if request else None,
                )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Jurisdiction violation: role {role} is restricted to district {assigned_dist}.",
            )
        return assigned_dist, requested_taluk_code

    # Taluk & Facility scoped roles (THO, PHC_MO)
    if role in ("THO", "PHC_MO"):
        assigned_dist = current_user.district_code
        assigned_taluk = current_user.taluk_code
        if assigned_dist is None or assigned_taluk is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Jurisdiction violation: role {role} requires both assigned district and taluk.",
            )
        if requested_district_code is not None and requested_district_code != assigned_dist:
            if db:
                AuditLogger.log_action(
                    db=db,
                    user_id=current_user.email,
                    user_role=role,
                    action="CROSS_JURISDICTION_DENIED",
                    resource=f"DISTRICT_{requested_district_code}",
                    outcome="DENIED",
                    details={"assigned_district": assigned_dist, "requested_district": requested_district_code},
                    ip_address=get_client_ip(request),
                    request_method=request.method if request else None,
                    request_path=request.url.path if request else None,
                )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Jurisdiction violation: role {role} cannot access district {requested_district_code}.",
            )
        if requested_taluk_code is not None and requested_taluk_code != assigned_taluk:
            if db:
                AuditLogger.log_action(
                    db=db,
                    user_id=current_user.email,
                    user_role=role,
                    action="CROSS_JURISDICTION_DENIED",
                    resource=f"TALUK_{requested_taluk_code}",
                    outcome="DENIED",
                    details={"assigned_taluk": assigned_taluk, "requested_taluk": requested_taluk_code},
                    ip_address=get_client_ip(request),
                    request_method=request.method if request else None,
                    request_path=request.url.path if request else None,
                )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Jurisdiction violation: role {role} is restricted to taluk {assigned_taluk}.",
            )
        return assigned_dist, assigned_taluk

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=f"Unrecognized role '{role}' cannot resolve jurisdiction.",
    )


def verify_record_jurisdiction(
    current_user: User,
    record_district_code: Optional[int],
    record_taluk_code: Optional[int] = None,
    db: Optional[Session] = None,
    request: Optional[Request] = None,
    resource_label: str = "RECORD",
) -> None:
    """Verifies that a target village/facility/recommendation/alert/report belongs to the caller's jurisdiction."""
    role = current_user.role
    if role in STATEWIDE_ROLES:
        return

    if current_user.district_code is None or record_district_code is None or record_district_code != current_user.district_code:
        if db:
            AuditLogger.log_action(
                db=db,
                user_id=current_user.email,
                user_role=role,
                action="CROSS_JURISDICTION_RECORD_DENIED",
                resource=resource_label,
                outcome="DENIED",
                details={"assigned_district": current_user.district_code, "record_district": record_district_code},
                ip_address=get_client_ip(request),
                request_method=request.method if request else None,
                request_path=request.url.path if request else None,
            )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: target record lies outside your assigned district jurisdiction.",
        )

    if role in ("THO", "PHC_MO"):
        if current_user.taluk_code is None or record_taluk_code is None or record_taluk_code != current_user.taluk_code:
            if db:
                AuditLogger.log_action(
                    db=db,
                    user_id=current_user.email,
                    user_role=role,
                    action="CROSS_JURISDICTION_RECORD_DENIED",
                    resource=resource_label,
                    outcome="DENIED",
                    details={"assigned_taluk": current_user.taluk_code, "record_taluk": record_taluk_code},
                    ip_address=get_client_ip(request),
                    request_method=request.method if request else None,
                    request_path=request.url.path if request else None,
                )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: target record lies outside your assigned taluk jurisdiction.",
            )
