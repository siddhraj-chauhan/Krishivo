"""Configuration settings for the Krishivo application."""

from functools import lru_cache
from typing import Any

from pydantic import BaseModel, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseModel):
    """Configuration settings for the PostgreSQL database."""
    host: str = Field(default="localhost")
    port: int = Field(default=5432)
    user: str = Field(default="krishivo")
    password: str = Field(default="change_me")
    name: str = Field(default="krishivo_db")
    url_override: str | None = Field(default=None)
    pool_size: int = Field(default=20)
    max_overflow: int = Field(default=10)
    pool_timeout: float = Field(default=30.0)
    pool_recycle: int = Field(default=1800)
    pool_pre_ping: bool = Field(default=True)
    isolation_level: str = Field(default="READ COMMITTED")
    echo_sql: bool = Field(default=False)
    statement_timeout: int | None = Field(default=30000)

    @property
    def url(self) -> str:
        """Returns the asyncpg connection DSN."""
        if self.url_override:
            return self.url_override
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}"

class RedisSettings(BaseModel):
    """Configuration settings for the Redis cache server."""
    host: str = Field(default="localhost")
    port: int = Field(default=6379)

    @property
    def url(self) -> str:
        """Returns the Redis connection URL."""
        return f"redis://{self.host}:{self.port}/0"

class QdrantSettings(BaseModel):
    """Configuration settings for the Qdrant vector database."""
    host: str = Field(default="localhost")
    port: int = Field(default=6333)

class MinioSettings(BaseModel):
    """Configuration settings for the MinIO object storage."""
    host: str = Field(default="localhost")
    port: int = Field(default=9000)
    access_key: str = Field(default="change_me")
    secret_key: str = Field(default="change_me")
    use_ssl: bool = Field(default=False)

    @property
    def endpoint(self) -> str:
        """Returns the host and port endpoint string."""
        return f"{self.host}:{self.port}"

class TelemetrySettings(BaseModel):
    """Configuration settings for OpenTelemetry telemetry."""
    service_name: str = Field(default="krishivo-backend")
    endpoint: str = Field(default="http://localhost:4317")
    traces_sampler: str = Field(default="always_on")

class PasswordPolicySettings(BaseModel):
    """Configuration settings for password validation rules."""
    min_length: int = Field(default=8)
    max_length: int = Field(default=64)
    require_uppercase: bool = Field(default=True)
    require_lowercase: bool = Field(default=True)
    require_number: bool = Field(default=True)
    require_special: bool = Field(default=True)

class SecuritySettings(BaseModel):
    """Security configurations including JWT and Auth."""
    secret_key: str = Field(default="super_secret_key_change_me_in_production")
    algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=30)
    refresh_token_expire_days: int = Field(default=7)
    password_policy: PasswordPolicySettings = Field(
        default_factory=PasswordPolicySettings
    )

class AppSettings(BaseSettings):
    """Global Application configuration settings.

    Reads from environment variables and .env file. Houses all nested settings.
    """
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    env: str = Field(default="development", validation_alias="ENV")
    debug: bool = Field(default=True, validation_alias="DEBUG")
    api_prefix: str = Field(default="/api", validation_alias="API_PREFIX")
    api_version: str = Field(default="v1", validation_alias="API_VERSION")
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")
    log_redact_keys: list[str] = Field(
        default_factory=lambda: [
            "password", "secret", "token", "authorization", "cookie",
            "api_key", "private_key", "access_token", "refresh_token"
        ],
        validation_alias="LOG_REDACT_KEYS"
    )

    db: DatabaseSettings = Field(default_factory=DatabaseSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    qdrant: QdrantSettings = Field(default_factory=QdrantSettings)
    minio: MinioSettings = Field(default_factory=MinioSettings)
    telemetry: TelemetrySettings = Field(default_factory=TelemetrySettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)

    # CORS Settings
    cors_allowed_origins: list[str] = Field(
        default_factory=lambda: ["*"],
        validation_alias="CORS_ALLOWED_ORIGINS",
    )
    cors_allow_credentials: bool = Field(
        default=True,
        validation_alias="CORS_ALLOW_CREDENTIALS",
    )
    cors_allow_methods: list[str] = Field(
        default_factory=lambda: ["*"],
        validation_alias="CORS_ALLOW_METHODS",
    )
    cors_allow_headers: list[str] = Field(
        default_factory=lambda: ["*"],
        validation_alias="CORS_ALLOW_HEADERS",
    )
    cors_max_age: int = Field(
        default=600,
        validation_alias="CORS_MAX_AGE",
    )

    # Security Headers
    security_headers_enabled: bool = Field(
        default=True,
        validation_alias="SECURITY_HEADERS_ENABLED",
    )
    csp_directives: str = Field(
        default="default-src 'self'",
        validation_alias="CSP_DIRECTIVES",
    )
    hsts_max_age: int = Field(
        default=31536000,
        validation_alias="HSTS_MAX_AGE",
    )
    referrer_policy: str = Field(
        default="strict-origin-when-cross-origin",
        validation_alias="REFERRER_POLICY",
    )
    permissions_policy: str = Field(
        default="camera=(), microphone=(), geolocation=()",
        validation_alias="PERMISSIONS_POLICY",
    )

    # GZip Settings
    gzip_enabled: bool = Field(
        default=True,
        validation_alias="GZIP_ENABLED",
    )
    gzip_min_size: int = Field(
        default=1024,
        validation_alias="GZIP_MIN_SIZE",
    )

    # Trusted Hosts
    trusted_hosts_enabled: bool = Field(
        default=False,
        validation_alias="TRUSTED_HOSTS_ENABLED",
    )
    trusted_hosts: list[str] = Field(
        default_factory=lambda: ["localhost", "127.0.0.1"],
        validation_alias="TRUSTED_HOSTS",
    )

    # Max Request Body Size (in bytes)
    max_content_length: int = Field(
        default=10485760,
        validation_alias="MAX_CONTENT_LENGTH",
    )

    # Rate Limiting Settings
    rate_limit_enabled: bool = Field(
        default=True,
        validation_alias="RATE_LIMIT_ENABLED",
    )
    rate_limit_default_limit: int = Field(
        default=100,
        validation_alias="RATE_LIMIT_DEFAULT_LIMIT",
    )
    rate_limit_default_period: int = Field(
        default=60,
        validation_alias="RATE_LIMIT_DEFAULT_PERIOD",
    )


    @model_validator(mode="before")
    @classmethod
    def assemble_settings(cls, values: Any) -> Any:
        """Parses flat environment variables into nested BaseModel config structures."""
        if not isinstance(values, dict):
            return values

        # Handle LOG_REDACT_KEYS comma-separated list parsing
        if "LOG_REDACT_KEYS" in values:
            raw_keys = values["LOG_REDACT_KEYS"]
            if isinstance(raw_keys, str):
                values["log_redact_keys"] = [
                    k.strip() for k in raw_keys.split(",") if k.strip()
                ]

        # Handle other comma-separated list parsing
        for key in [
            "CORS_ALLOWED_ORIGINS",
            "CORS_ALLOW_METHODS",
            "CORS_ALLOW_HEADERS",
            "TRUSTED_HOSTS",
        ]:
            if key in values:
                raw_val = values[key]
                if isinstance(raw_val, str):
                    values[key.lower()] = [
                        item.strip() for item in raw_val.split(",") if item.strip()
                    ]

        # Construct nested configurations from flat environment variables
        db_data = {
            "host": values.get("DB_HOST", "localhost"),
            "port": int(values.get("DB_PORT", 5432)),
            "user": values.get("DB_USER", "krishivo"),
            "password": values.get("DB_PASSWORD", "change_me"),
            "name": values.get("DB_NAME", "krishivo_db"),
            "url_override": values.get("DB_URL"),
            "pool_size": int(values.get("DB_POOL_SIZE", 20)),
            "max_overflow": int(values.get("DB_MAX_OVERFLOW", 10)),
            "pool_timeout": float(values.get("DB_POOL_TIMEOUT", 30.0)),
            "pool_recycle": int(values.get("DB_POOL_RECYCLE", 1800)),
            "pool_pre_ping": (
                str(values.get("DB_POOL_PRE_PING", "true")).lower()
                in ("true", "1", "yes")
            ),
            "isolation_level": values.get("DB_ISOLATION_LEVEL", "READ COMMITTED"),
            "echo_sql": (
                str(values.get("DB_ECHO", "false")).lower()
                in ("true", "1", "yes")
            ),
            "statement_timeout": (
                int(values.get("DB_STATEMENT_TIMEOUT", 30000) or 30000)
            ),
        }

        redis_data = {
            "host": values.get("REDIS_HOST", "localhost"),
            "port": int(values.get("REDIS_PORT", 6379)),
        }

        qdrant_data = {
            "host": values.get("QDRANT_HOST", "localhost"),
            "port": int(values.get("QDRANT_PORT", 6333)),
        }

        minio_data = {
            "host": values.get("MINIO_HOST", "localhost"),
            "port": int(values.get("MINIO_PORT", 9000)),
            "access_key": values.get("MINIO_ACCESS_KEY", "change_me"),
            "secret_key": values.get("MINIO_SECRET_KEY", "change_me"),
            "use_ssl": (
                str(values.get("MINIO_USE_SSL", "false")).lower()
                in ("true", "1", "yes")
            ),
        }

        telemetry_data = {
            "service_name": values.get("OTEL_SERVICE_NAME", "krishivo-backend"),
            "endpoint": values.get(
                "OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317"
            ),
            "traces_sampler": values.get("OTEL_TRACES_SAMPLER", "always_on"),
        }

        security_data = {
            "secret_key": values.get(
                "SECRET_KEY", "super_secret_key_change_me_in_production"
            ),
            "algorithm": values.get("ALGORITHM", "HS256"),
            "access_token_expire_minutes": int(
                values.get("ACCESS_TOKEN_EXPIRE_MINUTES", 30)
            ),
            "refresh_token_expire_days": int(
                values.get("REFRESH_TOKEN_EXPIRE_DAYS", 7)
            ),
            "password_policy": {
                "min_length": int(values.get("PASSWORD_MIN_LENGTH", 8)),
                "max_length": int(values.get("PASSWORD_MAX_LENGTH", 64)),
                "require_uppercase": str(
                    values.get("PASSWORD_REQUIRE_UPPERCASE", "true")
                ).lower() in ("true", "1", "yes"),
                "require_lowercase": str(
                    values.get("PASSWORD_REQUIRE_LOWERCASE", "true")
                ).lower() in ("true", "1", "yes"),
                "require_number": str(
                    values.get("PASSWORD_REQUIRE_NUMBER", "true")
                ).lower() in ("true", "1", "yes"),
                "require_special": str(
                    values.get("PASSWORD_REQUIRE_SPECIAL", "true")
                ).lower() in ("true", "1", "yes"),
            }
        }

        values["db"] = db_data
        values["redis"] = redis_data
        values["qdrant"] = qdrant_data
        values["minio"] = minio_data
        values["telemetry"] = telemetry_data
        values["security"] = security_data

        return values


@lru_cache
def get_settings() -> AppSettings:
    """Returns a cached lazy singleton instance of AppSettings."""
    return AppSettings()
