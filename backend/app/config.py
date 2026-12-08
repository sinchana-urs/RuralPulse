import os
import secrets
from pathlib import Path
from typing import List
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parent.parent
_LOCAL_SECRET_FILE = _BACKEND_DIR / ".ruralpulse_local_secret"
_PLACEHOLDER_SECRETS = {
    "replace-with-cryptographically-random-256bit-key",
    "supersecret",
    "secret",
    "changeme",
    "karnataka_rural_healthcare_intelligence_secret_key_2026_prod",
}


def _load_or_generate_secret_key() -> str:
    """
    Loads SECRET_KEY from environment/secrets manager.
    In non-production local environments only, persists a cryptographically random
    256-bit key in a gitignored local file rather than hardcoding a static secret.
    """
    env_key = os.getenv("SECRET_KEY", "").strip()
    environment = os.getenv("ENVIRONMENT", "development").lower()

    if env_key:
        if environment == "production" and (env_key.lower() in _PLACEHOLDER_SECRETS or len(env_key) < 32):
            raise RuntimeError(
                "CRITICAL SECURITY ERROR: Production SECRET_KEY must be a non-placeholder key >= 32 characters."
            )
        return env_key

    if environment == "production":
        raise RuntimeError(
            "CRITICAL SECURITY ERROR: SECRET_KEY environment variable must be configured in production."
        )

    if _LOCAL_SECRET_FILE.exists():
        stored = _LOCAL_SECRET_FILE.read_text(encoding="utf-8").strip()
        if len(stored) >= 32:
            return stored

    generated = secrets.token_urlsafe(48)
    try:
        _LOCAL_SECRET_FILE.write_text(generated, encoding="utf-8")
    except OSError:
        pass
    return generated


class Settings(BaseSettings):
    PROJECT_NAME: str = "RuralPulse — Healthcare Intelligence & Decision Support Platform"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    SECRET_KEY: str = _load_or_generate_secret_key()
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

    # Database (SQLite local fallback or PostgreSQL/PostGIS production)
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(_BACKEND_DIR / 'karnataka_health.db').as_posix()}"
    )

    # CORS Origins (Comma-separated list in environment)
    ALLOWED_ORIGINS: str = os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000"
    )

    # Mode Configuration
    DEMO_MODE: bool = os.getenv("DEMO_MODE", "false").lower() in ("true", "1", "yes")
    DEMO_USER_PASSWORD: str = os.getenv("DEMO_USER_PASSWORD", "")

    # Datasets & Audit Archive Paths
    DATASETS_DIR: str = os.getenv(
        "DATASETS_DIR",
        str(_BACKEND_DIR.parent / "data" / "datasets")
    )
    AUDIT_ARCHIVE_PATH: str = os.getenv(
        "AUDIT_ARCHIVE_PATH",
        str(_BACKEND_DIR / "audit_archive.jsonl")
    )
    DB_BACKUP_DIR: str = os.getenv(
        "DB_BACKUP_DIR",
        str(_BACKEND_DIR / "backups")
    )

    # External AI Provider Configuration (strictly from env, zero hardcoded secrets)
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "groq/compound-mini")

    WATSONX_API_KEY: str = os.getenv("WATSONX_API_KEY", "")
    WATSONX_PROJECT_ID: str = os.getenv("WATSONX_PROJECT_ID", "")
    WATSONX_DEPLOYMENT_ID: str = os.getenv("WATSONX_DEPLOYMENT_ID", "")
    WATSONX_URL: str = os.getenv("WATSONX_URL", "https://us-south.ml.cloud.ibm.com")
    WATSONX_MODEL_ID: str = os.getenv("WATSONX_MODEL_ID", "ibm/granite-3-8b-instruct")

    # External Govt Integration Flags (disabled unless authorized credentials configured)
    HMIS_API_URL: str = os.getenv("HMIS_API_URL", "")
    HMIS_API_KEY: str = os.getenv("HMIS_API_KEY", "")
    POSHAN_API_URL: str = os.getenv("POSHAN_API_URL", "")
    POSHAN_API_KEY: str = os.getenv("POSHAN_API_KEY", "")
    IMD_API_URL: str = os.getenv("IMD_API_URL", "")
    IMD_API_KEY: str = os.getenv("IMD_API_KEY", "")
    DVDMS_API_URL: str = os.getenv("DVDMS_API_URL", "")
    DVDMS_CLIENT_ID: str = os.getenv("DVDMS_CLIENT_ID", "")
    GPS_108_API_URL: str = os.getenv("GPS_108_API_URL", "")
    GPS_108_API_KEY: str = os.getenv("GPS_108_API_KEY", "")
    ABDM_BASE_URL: str = os.getenv("ABDM_BASE_URL", "")
    ABDM_CLIENT_ID: str = os.getenv("ABDM_CLIENT_ID", "")

    @property
    def allowed_origins_list(self) -> List[str]:
        origins = [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]
        if self.ENVIRONMENT.lower() == "production" and "*" in origins:
            raise RuntimeError(
                "CRITICAL SECURITY ERROR: Wildcard ALLOWED_ORIGINS ('*') is forbidden in production with credentials."
            )
        return [o for o in origins if o != "*"]

    @model_validator(mode="after")
    def validate_production_security(self) -> "Settings":
        if self.ENVIRONMENT.lower() == "production":
            key = (self.SECRET_KEY or "").strip()
            local_secret = (
                _LOCAL_SECRET_FILE.read_text(encoding="utf-8").strip()
                if _LOCAL_SECRET_FILE.exists()
                else ""
            )
            if not key or key.lower() in _PLACEHOLDER_SECRETS or len(key) < 32 or (local_secret and key == local_secret):
                raise RuntimeError(
                    "CRITICAL SECURITY ERROR: Production SECRET_KEY must be explicitly configured (non-placeholder, >= 32 chars, not dev fallback)."
                )
        return self

    model_config = SettingsConfigDict(
        case_sensitive=True,
        env_file=str(_BACKEND_DIR / ".env"),
        extra="ignore",
    )


settings = Settings()
