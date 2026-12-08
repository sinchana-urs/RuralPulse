from collections import defaultdict
from datetime import datetime, timedelta, timezone
from time import monotonic
from typing import Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import settings
from app.core.rbac import (
    ALL_ROLES,
    USER_ADMIN_ROLES,
    get_client_ip,
    get_current_user,
    oauth2_scheme,
    require_roles,
)
from app.database import get_db
from app.models.domain import RevokedToken, User
from app.models.schemas import (
    ChangePasswordRequest,
    CreateUserRequest,
    LoginRequest,
    ResetPasswordRequest,
    Token,
    UpdateUserRequest,
    UserResponse,
)
from app.services.audit_service import AuditLogger
from app.services.auth_service import (
    create_access_token,
    decode_access_token,
    get_password_hash,
    validate_password_strength,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["Authentication & User Governance"])

MAX_FAILED_LOGIN_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 300
_IP_FAILURE_TIMESTAMPS: Dict[str, List[float]] = defaultdict(list)


def _utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _is_ip_rate_limited(client_ip: str) -> bool:
    now_mono = monotonic()
    cutoff = now_mono - LOGIN_LOCKOUT_SECONDS
    recent = [ts for ts in _IP_FAILURE_TIMESTAMPS[client_ip] if ts >= cutoff]
    _IP_FAILURE_TIMESTAMPS[client_ip] = recent
    return len(recent) >= (MAX_FAILED_LOGIN_ATTEMPTS * 3)


def _to_user_response(u: User) -> UserResponse:
    return UserResponse(
        id=u.id,
        email=u.email,
        full_name=u.full_name,
        role=u.role,
        district_code=u.district_code,
        taluk_code=u.taluk_code,
        facility_id=u.facility_id,
        is_active=bool(u.is_active),
        is_demo=bool(u.is_demo),
    )


@router.post("/login", response_model=Token)
def login(login_data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email_clean = login_data.email.strip().lower()
    client_ip = get_client_ip(request) or "unknown"

    if _is_ip_rate_limited(client_ip):
        AuditLogger.log_action(
            db=db,
            user_id=email_clean,
            user_role="UNKNOWN",
            action="USER_LOGIN_RATE_LIMITED",
            resource="AUTH",
            outcome="DENIED",
            details={"reason": "Too many failed attempts from client IP"},
            ip_address=client_ip,
            request_method=request.method,
            request_path=request.url.path,
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed login attempts. Please wait 5 minutes before retrying.",
        )

    user = db.query(User).filter(User.email == email_clean).first()
    now_utc = _utc_now_naive()

    if user and (user.failed_login_attempts or 0) >= MAX_FAILED_LOGIN_ATTEMPTS and user.updated_at:
        unlock_at = user.updated_at + timedelta(seconds=LOGIN_LOCKOUT_SECONDS)
        if now_utc < unlock_at:
            AuditLogger.log_action(
                db=db,
                user_id=user.email,
                user_role=user.role,
                action="USER_LOGIN_LOCKED",
                resource="AUTH",
                target_record=f"USER_{user.id}",
                outcome="DENIED",
                details={"failed_attempts": user.failed_login_attempts},
                ip_address=client_ip,
                request_method=request.method,
                request_path=request.url.path,
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Account temporarily locked due to repeated failed login attempts. Try again in 5 minutes.",
            )
        user.failed_login_attempts = 0
        db.commit()

    if not user or not verify_password(login_data.password, user.hashed_password):
        _IP_FAILURE_TIMESTAMPS[client_ip].append(monotonic())
        if user:
            user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
            user.updated_at = now_utc
            db.commit()
        AuditLogger.log_action(
            db=db,
            user_id=email_clean,
            user_role=user.role if user else "UNKNOWN",
            action="USER_LOGIN_FAILED",
            resource="AUTH",
            outcome="FAILURE",
            details={"reason": "Invalid credentials"},
            ip_address=client_ip,
            request_method=request.method,
            request_path=request.url.path,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    if not user.is_active:
        AuditLogger.log_action(
            db=db,
            user_id=user.email,
            user_role=user.role,
            action="USER_LOGIN_BLOCKED",
            resource="AUTH",
            outcome="DENIED",
            details={"reason": "Account inactive"},
            ip_address=client_ip,
            request_method=request.method,
            request_path=request.url.path,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact System Administrator.",
        )

    access_token, jti, expires_at = create_access_token(
        data={
            "sub": user.email,
            "role": user.role,
            "district_code": user.district_code,
            "taluk_code": user.taluk_code,
            "facility_id": user.facility_id,
        }
    )

    user.failed_login_attempts = 0
    user.last_login_at = now_utc
    db.commit()

    AuditLogger.log_action(
        db=db,
        user_id=user.email,
        user_role=user.role,
        action="USER_LOGIN",
        resource="AUTH",
        target_record=f"USER_{user.id}",
        outcome="SUCCESS",
        details={"is_demo": bool(user.is_demo), "jti": jti},
        ip_address=get_client_ip(request),
        request_method=request.method,
        request_path=request.url.path,
    )

    return Token(
        access_token=access_token,
        token_type="bearer",
        role=user.role,
        user_name=user.full_name,
        email=user.email,
        district_code=user.district_code,
        taluk_code=user.taluk_code,
        facility_id=user.facility_id,
        is_demo=bool(user.is_demo),
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    )


@router.post("/logout")
def logout(
    request: Request,
    token: str = Depends(oauth2_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payload = decode_access_token(token)
    if payload and "jti" in payload:
        jti = payload["jti"]
        exp_ts = payload.get("exp")
        exp_dt = datetime.fromtimestamp(exp_ts, tz=timezone.utc).replace(tzinfo=None) if exp_ts else None
        if not db.query(RevokedToken).filter(RevokedToken.jti == jti).first():
            db.add(RevokedToken(jti=jti, user_email=current_user.email, expires_at=exp_dt))
            db.commit()

    AuditLogger.log_action(
        db=db,
        user_id=current_user.email,
        user_role=current_user.role,
        action="USER_LOGOUT",
        resource="AUTH",
        outcome="SUCCESS",
        ip_address=get_client_ip(request),
        request_method=request.method,
        request_path=request.url.path,
    )
    return {"status": "LOGGED_OUT", "message": "Token revoked cleanly."}


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return _to_user_response(current_user)


@router.post("/change-password")
def change_own_password(
    req: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(req.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    ok, msg = validate_password_strength(req.new_password)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    current_user.hashed_password = get_password_hash(req.new_password)
    current_user.updated_at = _utc_now_naive()
    db.commit()

    AuditLogger.log_action(
        db=db,
        user_id=current_user.email,
        user_role=current_user.role,
        action="USER_PASSWORD_CHANGED",
        resource=f"USER_{current_user.id}",
        outcome="SUCCESS",
        ip_address=get_client_ip(request),
        request_method=request.method,
        request_path=request.url.path,
    )
    return {"status": "SUCCESS", "message": "Password updated securely."}


def _validate_role_jurisdiction(
    role: str,
    district_code: Optional[int],
    taluk_code: Optional[int],
    facility_id: Optional[str],
) -> None:
    if role in ("DHO", "MMU_COORDINATOR") and district_code is None:
        raise HTTPException(status_code=400, detail=f"Role '{role}' requires an assigned district_code.")
    if role == "THO" and (district_code is None or taluk_code is None):
        raise HTTPException(status_code=400, detail="Role 'THO' requires both district_code and taluk_code.")
    if role == "PHC_MO" and (district_code is None or taluk_code is None or not (facility_id or "").strip()):
        raise HTTPException(status_code=400, detail="Role 'PHC_MO' requires district_code, taluk_code, and facility_id.")


@router.post("/register", response_model=UserResponse)
def register_user(
    user_data: CreateUserRequest,
    request: Request,
    current_user: User = Depends(require_roles(USER_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    email_clean = user_data.email.strip().lower()
    if user_data.role not in ALL_ROLES:
        raise HTTPException(status_code=400, detail=f"Invalid role. Allowed roles: {', '.join(ALL_ROLES)}")

    ok, msg = validate_password_strength(user_data.password)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    clean_facility = user_data.facility_id.strip() if user_data.facility_id else None
    _validate_role_jurisdiction(user_data.role, user_data.district_code, user_data.taluk_code, clean_facility)

    existing = db.query(User).filter(User.email == email_clean).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"User with email '{email_clean}' already exists.",
        )

    new_user = User(
        email=email_clean,
        hashed_password=get_password_hash(user_data.password),
        full_name=user_data.full_name.strip(),
        role=user_data.role,
        district_code=user_data.district_code,
        taluk_code=user_data.taluk_code,
        facility_id=user_data.facility_id,
        is_active=True,
        is_demo=False,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    AuditLogger.log_action(
        db=db,
        user_id=current_user.email,
        user_role=current_user.role,
        action="USER_PROVISIONED",
        resource=f"USER_{new_user.id}",
        target_record=new_user.email,
        outcome="SUCCESS",
        new_values={
            "email": new_user.email,
            "role": new_user.role,
            "district_code": new_user.district_code,
            "taluk_code": new_user.taluk_code,
            "facility_id": new_user.facility_id,
        },
        ip_address=get_client_ip(request),
        request_method=request.method,
        request_path=request.url.path,
    )

    return _to_user_response(new_user)


@router.get("/users", response_model=List[UserResponse])
def list_users(
    current_user: User = Depends(require_roles(USER_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.id.desc()).all()
    return [_to_user_response(u) for u in users]


@router.patch("/users/{user_id}", response_model=UserResponse)
def update_user_account(
    user_id: int,
    req: UpdateUserRequest,
    request: Request,
    current_user: User = Depends(require_roles(USER_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")

    if target.id == current_user.id and req.is_active is False:
        raise HTTPException(status_code=400, detail="Administrators cannot deactivate their own active session account.")

    prev_vals = {
        "role": target.role,
        "district_code": target.district_code,
        "taluk_code": target.taluk_code,
        "facility_id": target.facility_id,
        "is_active": target.is_active,
    }

    if req.role is not None:
        if req.role not in ALL_ROLES:
            raise HTTPException(status_code=400, detail="Invalid role specified.")
        target.role = req.role
    if req.district_code is not None:
        target.district_code = req.district_code
    if req.taluk_code is not None:
        target.taluk_code = req.taluk_code
    if req.facility_id is not None:
        target.facility_id = req.facility_id.strip() or None
    if req.is_active is not None:
        target.is_active = req.is_active

    _validate_role_jurisdiction(target.role, target.district_code, target.taluk_code, target.facility_id)

    target.updated_at = _utc_now_naive()
    db.commit()
    db.refresh(target)

    AuditLogger.log_action(
        db=db,
        user_id=current_user.email,
        user_role=current_user.role,
        action="USER_UPDATED",
        resource=f"USER_{target.id}",
        target_record=target.email,
        outcome="SUCCESS",
        previous_values=prev_vals,
        new_values={
            "role": target.role,
            "district_code": target.district_code,
            "taluk_code": target.taluk_code,
            "facility_id": target.facility_id,
            "is_active": target.is_active,
        },
        ip_address=get_client_ip(request),
        request_method=request.method,
        request_path=request.url.path,
    )
    return _to_user_response(target)


@router.post("/users/{user_id}/reset-password")
def admin_reset_password(
    user_id: int,
    req: ResetPasswordRequest,
    request: Request,
    current_user: User = Depends(require_roles(USER_ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")

    ok, msg = validate_password_strength(req.new_password)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    target.hashed_password = get_password_hash(req.new_password)
    target.failed_login_attempts = 0
    target.updated_at = _utc_now_naive()
    db.commit()

    AuditLogger.log_action(
        db=db,
        user_id=current_user.email,
        user_role=current_user.role,
        action="USER_PASSWORD_RESET",
        resource=f"USER_{target.id}",
        target_record=target.email,
        outcome="SUCCESS",
        ip_address=get_client_ip(request),
        request_method=request.method,
        request_path=request.url.path,
    )
    return {"status": "SUCCESS", "message": f"Password reset for {target.email}."}


@router.get("/roles")
def get_role_definitions(current_user: User = Depends(get_current_user)):
    """Returns canonical 7-role RBAC specification."""
    return [
        {"role": "STATE_ADMIN", "label": "State Health Administrator", "scope": "Statewide (31 Districts)"},
        {"role": "STATE_HEALTH_OFFICER", "label": "State Health Officer", "scope": "Statewide Public Health Oversight"},
        {"role": "DHO", "label": "District Health Officer", "scope": "Assigned District"},
        {"role": "THO", "label": "Taluk Health Officer", "scope": "Assigned Taluk"},
        {"role": "PHC_MO", "label": "PHC Medical Officer", "scope": "Assigned PHC / Facility"},
        {"role": "MMU_COORDINATOR", "label": "MMU Coordinator", "scope": "Assigned District MMU Fleet"},
        {"role": "SYS_ADMIN", "label": "System Administrator", "scope": "Technical Administration (No Clinical Approval)"},
    ]
