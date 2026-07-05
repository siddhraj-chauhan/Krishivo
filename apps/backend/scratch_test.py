import os
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    host: str = Field(default="localhost", validation_alias="DB_HOST")
    port: int = Field(default=5432, validation_alias="DB_PORT")
    user: str = Field(default="krishivo", validation_alias="DB_USER")
    password: str = Field(default="krishivo_password", validation_alias="DB_PASSWORD")
    name: str = Field(default="krishivo_db", validation_alias="DB_NAME")

class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
    env: str = Field(default="development", validation_alias="ENV")
    debug: bool = Field(default=True, validation_alias="DEBUG")
    api_prefix: str = Field(default="/api", validation_alias="API_PREFIX")
    api_version: str = Field(default="v1", validation_alias="API_VERSION")

    db: DatabaseSettings = Field(default_factory=DatabaseSettings)

# Mock env
os.environ["DB_HOST"] = "mock_host"
os.environ["ENV"] = "production"

settings = AppSettings()
print("ENV:", settings.env)
print("DB_HOST:", settings.db.host)
