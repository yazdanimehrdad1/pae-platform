"""Configuration (pydantic-settings), read from the environment and this service's .env.

On a box, systemd passes /etc/edge-mux/config.env and mounts the token file; nothing else
configures it. Everything else the box needs (devices, points, addresses) comes from the poll plan.
"""

from pathlib import Path
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from edge_mux.constants import CLOUD_URL_PLAIN_HTTP_HOSTS

# services/edge-mux/.env, anchored to this file so it loads the same way from any CWD.
SERVICE_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=SERVICE_ENV_FILE, env_file_encoding="utf-8", extra="ignore")

    cloud_url: str = Field(
        default="http://localhost:5173",
        alias="EDGE_CLOUD_URL",
        description="PlusDAS's address (its web origin); the box calls <url>/api/edge/...",
    )
    allow_plain_http: bool = Field(
        default=False,
        alias="EDGE_ALLOW_PLAIN_HTTP",
        description="Allow an http:// EDGE_CLOUD_URL to another host (the token then travels in clear text; tests only)",
    )
    token: SecretStr | None = Field(default=None, alias="EDGE_TOKEN", description="The box token (prefer EDGE_TOKEN_FILE)")
    token_file: Path | None = Field(default=None, alias="EDGE_TOKEN_FILE", description="A file holding the box token")
    data_dir: Path = Field(default=Path("data"), alias="EDGE_DATA_DIR", description="Plan cache, queue and heartbeat")
    poll_interval_seconds: float = Field(default=10.0, gt=0, alias="EDGE_POLL_INTERVAL_SECONDS")
    plan_check_seconds: float = Field(default=120.0, gt=0, alias="EDGE_PLAN_CHECK_SECONDS")
    plan_refresh_seconds: float = Field(
        default=3600.0, gt=0, alias="EDGE_PLAN_REFRESH_SECONDS",
        description="Fetch the whole plan this often even if the fingerprint didn't change (a safety net)",
    )
    status_seconds: float = Field(
        default=60.0, gt=0, alias="EDGE_STATUS_SECONDS",
        description="How often the box reports how it reads each device",
    )
    upload_batches: int = Field(default=200, ge=1, le=500, alias="EDGE_UPLOAD_BATCHES")
    max_queue_batches: int = Field(
        default=1_000_000, ge=1000, alias="EDGE_MAX_QUEUE_BATCHES",
        description="Oldest batches are dropped beyond this (about a month of 3 devices every 10 s)",
    )
    modbus_timeout_seconds: float = Field(default=3.0, gt=0, alias="EDGE_MODBUS_TIMEOUT_SECONDS")
    http_timeout_seconds: float = Field(default=30.0, gt=0, alias="EDGE_HTTP_TIMEOUT_SECONDS")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    @model_validator(mode="after")
    def _cloud_url_is_https(self) -> "Settings":
        # The box sends its token on every call: over plain HTTP anyone on the path could read it.
        parts = urlsplit(self.cloud_url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ValueError(f"EDGE_CLOUD_URL must be an http(s) URL, got {self.cloud_url!r}")
        if (
            parts.scheme == "http"
            and parts.hostname not in CLOUD_URL_PLAIN_HTTP_HOSTS
            and not self.allow_plain_http
        ):
            raise ValueError(
                f"EDGE_CLOUD_URL must use https:// ({parts.hostname} is not local); "
                "EDGE_ALLOW_PLAIN_HTTP=true allows http:// for tests"
            )
        return self

    def read_token(self) -> str | None:
        """The token from EDGE_TOKEN_FILE if it exists and isn't empty, else EDGE_TOKEN; None = not paired yet."""
        if self.token_file is not None and self.token_file.is_file():
            token = self.token_file.read_text(encoding="utf-8").strip()
            if token:
                return token
        return self.token.get_secret_value().strip() or None if self.token is not None else None
