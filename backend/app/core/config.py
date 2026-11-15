"""Application configuration, loaded from environment variables and the root ``.env`` file.

Real environment variables always take priority over values in ``.env``.
No secret has a default value: a missing ``DB_PASSWORD`` stops the app at startup.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

# backend/app/core/config.py -> repository root
ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Application ---
    app_name: str = "Boutique Management System API"
    app_version: str = "0.1.0"
    app_env: Literal["development", "testing", "production"] = "development"
    debug: bool = False
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"

    # --- Authentication ---
    jwt_secret: SecretStr  # required, intentionally no default
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # --- CORS ---
    # Comma-separated list of allowed browser origins. Wildcards are not allowed.
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    # Comma-separated hostnames accepted by the ASGI Host header middleware.
    trusted_hosts: str = "localhost,127.0.0.1"
    max_request_body_bytes: int = 1_048_576

    # --- Database (MySQL 8) ---
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "boutique_user"
    db_password: SecretStr  # required, intentionally no default
    db_name: str = "boutique_db"
    # Separate database used only by the integration tests. Never the application database.
    test_db_name: str = "boutique_test"
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_recycle_seconds: int = 1800
    db_echo: bool = False

    @field_validator("cors_origins")
    @classmethod
    def _validate_cors_origins(cls, value: str) -> str:
        origins = [o.strip() for o in value.split(",") if o.strip()]
        for origin in origins:
            if "*" in origin:
                raise ValueError("CORS_ORIGINS must list explicit origins; wildcards are not allowed.")
            if not origin.startswith(("http://", "https://")):
                raise ValueError(f"CORS origin must start with http:// or https://: {origin!r}")
        return ",".join(origins)

    @field_validator("trusted_hosts")
    @classmethod
    def _validate_trusted_hosts(cls, value: str) -> str:
        hosts = [host.strip() for host in value.split(",") if host.strip()]
        if not hosts or "*" in hosts:
            raise ValueError("TRUSTED_HOSTS must contain explicit hostnames; wildcards are not allowed.")
        return ",".join(hosts)

    @field_validator("jwt_secret")
    @classmethod
    def _validate_jwt_secret(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 32:
            raise ValueError("JWT_SECRET must contain at least 32 characters.")
        return value

    @model_validator(mode="after")
    def _validate_environment_rules(self) -> "Settings":
        if self.app_env == "production" and self.debug:
            raise ValueError("DEBUG must be false when APP_ENV=production.")
        if self.test_db_name == self.db_name:
            raise ValueError("TEST_DB_NAME must differ from DB_NAME so tests never touch application data.")
        if self.access_token_expire_minutes < 5 or self.access_token_expire_minutes > 1440:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be between 5 and 1440.")
        if self.max_request_body_bytes < 16_384 or self.max_request_body_bytes > 10_485_760:
            raise ValueError("MAX_REQUEST_BODY_BYTES must be between 16384 and 10485760.")
        if self.jwt_algorithm != "HS256":
            raise ValueError("Only HS256 is supported for the Phase 2 access token.")
        if self.is_production:
            if any(origin.startswith("http://") for origin in self.cors_origin_list):
                raise ValueError("Production CORS origins must use HTTPS.")
            if self.jwt_secret.get_secret_value().lower().startswith("replace-with"):
                raise ValueError("JWT_SECRET must be replaced before production startup.")
            if self.db_password.get_secret_value().lower() in {"change-me", "password", "secret"}:
                raise ValueError("DB_PASSWORD must be replaced before production startup.")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o for o in self.cors_origins.split(",") if o]

    @property
    def trusted_host_list(self) -> list[str]:
        return [host for host in self.trusted_hosts.split(",") if host]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    def _build_url(self, database: str) -> URL:
        # URL.create() escapes special characters in the password safely.
        return URL.create(
            drivername="mysql+pymysql",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=database,
            query={"charset": "utf8mb4"},
        )

    @property
    def database_url(self) -> URL:
        return self._build_url(self.db_name)

    @property
    def test_database_url(self) -> URL:
        return self._build_url(self.test_db_name)


@lru_cache
def get_settings() -> Settings:
    return Settings()
