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

    @property
    def url(self) -> str:
        """Returns the asyncpg connection DSN."""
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

        # Construct nested configurations from flat environment variables
        db_data = {
            "host": values.get("DB_HOST", "localhost"),
            "port": int(values.get("DB_PORT", 5432)),
            "user": values.get("DB_USER", "krishivo"),
            "password": values.get("DB_PASSWORD", "change_me"),
            "name": values.get("DB_NAME", "krishivo_db"),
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

        values["db"] = db_data
        values["redis"] = redis_data
        values["qdrant"] = qdrant_data
        values["minio"] = minio_data
        values["telemetry"] = telemetry_data

        return values

@lru_cache
def get_settings() -> AppSettings:
    """Returns a cached lazy singleton instance of AppSettings."""
    return AppSettings()
