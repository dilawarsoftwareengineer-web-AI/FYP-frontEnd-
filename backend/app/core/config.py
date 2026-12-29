"""Application configuration (pydantic-settings).

All secrets come from the environment. Development/test environments get
clearly-insecure defaults; production refuses to start without real values.
"""
from __future__ import annotations

import base64
import ipaddress
from urllib.parse import urlsplit
import logging
from functools import cached_property
from typing import Literal

from dotenv import load_dotenv
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("venturebridge.config")

# Modules that read os.environ directly (e.g. the assistant provider) must see .env too.
load_dotenv(".env")

_DEV_SECRET = "dev-insecure-secret-key-change-me-0000000000"


def _is_local_url(url: str) -> bool:
    """Loopback, a private address, or a one-word host such as a Docker service name."""
    parts = urlsplit(url)
    host = parts.hostname or ""
    if parts.scheme not in ("http", "https") or not host or parts.username or parts.password:
        return False
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return host == "localhost" or host == "host.docker.internal" or "." not in host
    return (address.is_private or address.is_loopback) and not address.is_link_local


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False)

    environment: Literal["development", "test", "production"] = "development"
    app_name: str = "VentureBridge API"
    # TS-2 is a preview of a proposed score (docs/implementation/TRUST_SCORE_TS2.md). It never replaces the live one.
    trust_policy_ts2: Literal["off", "preview"] = "off"
    ts2_check_validity_days: int = 365  # suggested; how long an official confirmation is relied on
    log_level: str = "INFO"

    # Document category check. "shadow": a wrong-looking upload is held for review. "enforce": it is rejected,
    # and only when the OCR rules and the local vision model agree.
    document_classification_mode: Literal["off", "shadow", "enforce"] = "shadow"
    qwen_mode: Literal["off", "local"] = "off"
    qwen_base_url: str = ""          # OpenAI-compatible base, e.g. http://vision:8080/v1
    qwen_vision_model: str = ""
    qwen_api_key: str | None = None
    qwen_timeout_seconds: float = Field(default=45.0, gt=0)
    qwen_max_retries: int = Field(default=2, ge=0, le=5)
    qwen_allow_cloud: bool = False
    fbr_atl_mode: Literal["off", "manual_import"] = "manual_import"  # nothing is fetched from FBR
    secp_remote_lookup: bool = False  # no authorised service yet; see app/trust/secp_connector.py
    secp_approved_hosts: str = ""  # exact hosts, comma separated; empty until confirmed from a real certificate
    fbr_atl_max_age_days: int = Field(default=14, ge=1)  # suggested; older releases are inconclusive

    secret_key: str = _DEV_SECRET
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    bcrypt_rounds: int = 12

    database_url: str = "sqlite:///./venturebridge.db"

    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    frontend_url: str = "http://localhost:3000"
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cookie_domain: str | None = None
    session_cookie_name: str = "vb_session"
    csrf_cookie_name: str = "vb_csrf"
    csrf_header_name: str = "X-CSRF-Token"

    password_reset_expire_minutes: int = 30
    login_max_failures: int = 5
    login_window_minutes: int = 15
    auth_rate_limit_per_minute: int = 30

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from: str = "no-reply@venturebridge.local"
    smtp_starttls: bool = True

    # base64-encoded 32-byte keys (AES-256-GCM)
    message_encryption_key: str | None = None
    storage_encryption_key: str | None = None
    max_upload_mb: int = 10

    trust_score_verified_threshold: int = 70
    # "external": a separate `python -m app.jobs.worker` process runs the queue (Docker, production).
    job_runner: Literal["inprocess", "external"] = "inprocess"
    usd_pkr: float = Field(default=280.0, gt=0)  # converts PKR figures for the model trained on US dollar data
    model_timeout_seconds: float = Field(default=10.0, gt=0)
    runway_warning_months: float = 6.0  # FR-10.3: warn when runway falls below this

    # MongoDB 7: required. Holds uploaded files (GridFS), analytics events, application logs and the audit mirror.
    # While it is unreachable, file features answer 503; event and log writes are skipped and logged.
    mongo_url: str | None = None
    mongo_db: str = "venturebridge"
    mongo_timeout_ms: int = 2000

    # Retention (SDS 4.4 / 4.6, NFR-PR1)
    deletion_grace_days: int = 30          # documents/CNIC removed within 30 days of a deletion request
    app_log_retention_days: int = 90
    audit_log_retention_days: int = 365    # at least 12 months

    @property
    def secp_approved_host_list(self) -> list[str]:
        return [h.strip().lower() for h in self.secp_approved_hosts.split(",") if h.strip()]

    @model_validator(mode="after")
    def _validate(self) -> "Settings":
        if self.qwen_mode == "local":
            if not self.qwen_base_url or not self.qwen_vision_model:
                raise ValueError("QWEN_BASE_URL and QWEN_VISION_MODEL are required when QWEN_MODE=local")
            if not self.qwen_allow_cloud and not _is_local_url(self.qwen_base_url):
                raise ValueError("QWEN_BASE_URL must be this machine or a private network address (QWEN_ALLOW_CLOUD=false)")
        if self.jwt_expire_minutes <= 0 or self.jwt_expire_minutes > 24 * 60:
            raise ValueError("JWT_EXPIRE_MINUTES must be between 1 and 1440")
        if not 4 <= self.bcrypt_rounds <= 16:
            raise ValueError("BCRYPT_ROUNDS must be between 4 and 16")
        for name in ("message_encryption_key", "storage_encryption_key"):
            val = getattr(self, name)
            if val:
                try:
                    raw = base64.b64decode(val, validate=True)
                except Exception as exc:  # noqa: BLE001
                    raise ValueError(f"{name.upper()} must be base64") from exc
                if len(raw) != 32:
                    raise ValueError(f"{name.upper()} must decode to 32 bytes")
        if self.deletion_grace_days < 0 or self.deletion_grace_days > 30:
            raise ValueError("DELETION_GRACE_DAYS must be between 0 and 30 (NFR-PR1)")
        if self.audit_log_retention_days < 365:
            raise ValueError("AUDIT_LOG_RETENTION_DAYS must be at least 365 (12 months)")
        if self.app_log_retention_days < 1:
            raise ValueError("APP_LOG_RETENTION_DAYS must be positive")
        if not self.database_url.startswith(("sqlite", "postgresql")):
            raise ValueError("DATABASE_URL must be a sqlite:// or postgresql:// URL")
        if not self.mongo_url:
            raise ValueError("MONGO_URL is required: uploaded files are stored in MongoDB")
        if not self.mongo_url.startswith(("mongodb://", "mongodb+srv://")):
            raise ValueError("MONGO_URL must start with mongodb:// or mongodb+srv://")
        if self.environment == "production":
            problems = []
            if self.secret_key == _DEV_SECRET or len(self.secret_key) < 32:
                problems.append("SECRET_KEY must be set to a random value of at least 32 characters")
            if not self.message_encryption_key:
                problems.append("MESSAGE_ENCRYPTION_KEY is required")
            if not self.storage_encryption_key:
                problems.append("STORAGE_ENCRYPTION_KEY is required")
            if self.trust_policy_ts2 != "off":
                problems.append("TRUST_POLICY_TS2 must be off until the policy is approved for release")
            if not self.cookie_secure:
                problems.append("COOKIE_SECURE must be true")
            if "*" in self.cors_origin_list:
                problems.append("CORS_ORIGINS must not contain '*'")
            if problems:
                raise ValueError("Invalid production configuration: " + "; ".join(problems))
        if self.cookie_samesite == "none" and not self.cookie_secure:
            raise ValueError("COOKIE_SAMESITE=none requires COOKIE_SECURE=true")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @cached_property
    def message_key_bytes(self) -> bytes:
        return self._key("message_encryption_key", b"vb-message-key")

    @cached_property
    def storage_key_bytes(self) -> bytes:
        return self._key("storage_encryption_key", b"vb-storage-key")

    def _key(self, name: str, info: bytes) -> bytes:
        val = getattr(self, name)
        if val:
            return base64.b64decode(val)
        # Development only: derive a key from SECRET_KEY (production requires explicit keys).
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF

        logger.warning("%s not set; deriving development key from SECRET_KEY", name.upper())
        return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=info).derive(self.secret_key.encode())


settings = Settings()
