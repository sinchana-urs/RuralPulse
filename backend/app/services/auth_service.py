import uuid
import re
import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from app.config import settings

BCRYPT_WORK_FACTOR = 12
JWT_ISSUER = "ruralpulse-karnataka-auth"
_DISALLOWED_WEAK_PASSWORDS = {
    "password", "password123", "12345678", "123456789", "qwerty123",
    "admin123", "admin1234", "dho12345", "sho12345", "tho12345",
    "phc12345", "mmu12345", "sys12345", "demo1234", "ruralpulse",
}


def validate_password_strength(password: str) -> Tuple[bool, str]:
    """Enforces baseline password complexity and blocks common/default passwords."""
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return False, "Password must contain at least one letter and one digit."
    if password.strip().lower() in _DISALLOWED_WEAK_PASSWORDS:
        return False, "Password is too common or matches a known default password. Choose a stronger secret."
    return True, "OK"


def get_password_hash(password: str) -> str:
    """Generates a salted bcrypt hash (work factor 12) for password storage."""
    pwd_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt(rounds=BCRYPT_WORK_FACTOR)
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifies a plain password strictly against the stored bcrypt hash.
    Zero hardcoded backdoor passwords or bypass lists are permitted.
    """
    if not plain_password or not hashed_password:
        return False
    # Only accept valid bcrypt hashes ($2a$, $2b$, $2y$). Legacy weak hashes must be rotated.
    if hashed_password.startswith(("$2a$", "$2b$", "$2y$")):
        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"),
                hashed_password.encode("utf-8"),
            )
        except (ValueError, TypeError):
            return False
    return False


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> Tuple[str, str, datetime]:
    """
    Creates a signed JWT access token with unique jti, issued-at, and expiration claims.
    Returns (encoded_jwt, jti, expires_at).
    """
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    jti = str(uuid.uuid4())
    to_encode.update({
        "exp": expire,
        "iat": now,
        "jti": jti,
        "iss": JWT_ISSUER,
    })
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt, jti, expire


def decode_access_token(token: str) -> Optional[dict]:
    """Decodes and validates a JWT access token signature, issuer, and expiry."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            issuer=JWT_ISSUER,
            options={"require": ["exp", "sub", "jti", "iss"]},
        )
        return payload
    except jwt.PyJWTError:
        return None
