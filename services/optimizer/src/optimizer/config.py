"""Service configuration (pydantic-settings), read from the environment and this service's .env."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# services/optimizer/.env, anchored to this file so it loads the same way from any CWD.
# Never a parent directory's .env.
SERVICE_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=SERVICE_ENV_FILE, env_file_encoding="utf-8", extra="ignore"
    )

    api_host: str = Field(default="127.0.0.1", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    # This service's Postgres (sizing studies). Host default = the compose port mapping.
    database_url: str = Field(
        default="postgresql+asyncpg://optimizer:optimizer@localhost:5438/optimizer",
        alias="DATABASE_URL",
    )
    # backend-ot's base URL: the historian the sizing tool reads load profiles from.
    backend_ot_url: str = Field(default="http://localhost:8000", alias="BACKEND_OT_URL")
    backend_ot_timeout_s: float = Field(default=30.0, alias="BACKEND_OT_TIMEOUT_S")


settings = Settings()
