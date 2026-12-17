"""
Application configuration using Pydantic Settings.

Environment-driven configuration with validation and type safety.
"""

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# services/backend-ot/.env — anchored to this file so it loads the same way from any CWD
# (make run from src/, scripts/, tests, the container's /app). Never a parent directory's .env.
SERVICE_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=SERVICE_ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        # Deployment environments carry vars this service doesn't consume
        # (e.g. legacy MAIN_SEL_751_POLL_*); don't fail startup on them.
        extra="ignore",
    )

    # Where the service runs: local (laptop, tests), dev or prod (the clouds; deploy.sh sets it).
    # Outside local: no /docs, /redoc or /openapi.json (`make contract` still renders the spec).
    deploy_env: Literal["local", "dev", "prod"] = Field(default="local", alias="DEPLOY_ENV")

    # Modbus Configuration
    modbus_host: str = Field(default="localhost", alias="AGGREGATOR_MODBUS_HOST")
    modbus_port: int = Field(default=502, alias="AGGREGATOR_MODBUS_PORT")
    modbus_device_id: int = Field(default=1, alias="AGGREGATOR_SERVER_ID")
    # One read's timeout. A failed read is not retried within the cycle: the next cycle is the retry.
    modbus_timeout_s: float = Field(default=5.0, gt=0, alias="MODBUS_TIMEOUT_S")
    # Endpoint lanes read in parallel (threads, kept off the event loop so a slow or dead device
    # never stalls the API). One lane = one host:port, read over one connection.
    modbus_poll_workers: int = Field(default=4, ge=1, alias="MODBUS_POLL_WORKERS")
    # Connections this process opens to one host:port at once (poller and probes together).
    # SEL RTACs refuse parallel sessions, so 1.
    modbus_sessions_per_endpoint: int = Field(default=1, ge=1, alias="MODBUS_SESSIONS_PER_ENDPOINT")
    # A lane starts a read only if it can time out this long before the next cycle starts
    # (time left to store the readings).
    modbus_lane_deadline_margin_s: float = Field(default=0.5, ge=0, alias="MODBUS_LANE_DEADLINE_MARGIN_S")
    # An endpoint that fails to connect this many cycles in a row is then tried only once every
    # MODBUS_DEAD_ENDPOINT_BACKOFF_CYCLES cycles, until it connects again.
    modbus_dead_endpoint_failures: int = Field(default=3, ge=1, alias="MODBUS_DEAD_ENDPOINT_FAILURES")
    modbus_dead_endpoint_backoff_cycles: int = Field(
        default=5, ge=1, alias="MODBUS_DEAD_ENDPOINT_BACKOFF_CYCLES"
    )

    # Server Configuration
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    # Auto-reload on code changes: host development only (`make run` sets it). Never in images.
    api_reload: bool = Field(default=False, alias="API_RELOAD")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # Redis Configuration
    redis_host: str = Field(default="localhost", alias="REDIS_HOST")
    redis_port: int = Field(default=6379, alias="REDIS_PORT")
    redis_db: int = Field(default=0, alias="REDIS_DB")
    redis_password: str | None = Field(default=None, alias="REDIS_PASSWORD")
    redis_socket_timeout: float = Field(default=5.0, alias="REDIS_SOCKET_TIMEOUT")
    redis_socket_connect_timeout: float = Field(default=5.0, alias="REDIS_SOCKET_CONNECT_TIMEOUT")
    redis_max_connections: int = Field(default=50, alias="REDIS_MAX_CONNECTIONS")
    redis_decode_responses: bool = Field(default=True, alias="REDIS_DECODE_RESPONSES")
    redis_health_check_interval: int = Field(default=30, alias="REDIS_HEALTH_CHECK_INTERVAL")
    # Retries after a failed Redis command (connection/timeout errors), with exponential backoff
    # capped at REDIS_RETRY_BACKOFF_CAP_S. Kept small on purpose: redis-py's own default (10
    # retries) makes every call wait ~30 s while Redis is down, which stalled startup, /readyz
    # and the scheduler. Most of the API doesn't need Redis, so failing fast keeps it serving.
    redis_retries: int = Field(default=1, ge=0, alias="REDIS_RETRIES")
    redis_retry_backoff_cap_s: float = Field(default=0.5, gt=0, alias="REDIS_RETRY_BACKOFF_CAP_S")

    # Cache Configuration
    cache_key_prefix: str = Field(default="pae_backend_ot", alias="CACHE_KEY_PREFIX")

    # Database Configuration
    postgres_host: str = Field(default="localhost", alias="POSTGRES_HOST")
    postgres_port: int = Field(default=5432, alias="POSTGRES_PORT")
    postgres_db: str = Field(default="pae_backend_ot", alias="POSTGRES_DB")
    postgres_user: str = Field(default="pae_backend_ot_user", alias="POSTGRES_USER")
    # Secret: no default on purpose — a missing POSTGRES_PASSWORD must fail loudly at
    # startup rather than silently connect with a known-bad value. Supplied via .env
    # locally and GCP Secret Manager (written to the VM at deploy) in production.
    postgres_password: str = Field(alias="POSTGRES_PASSWORD")
    database_pool_size: int = Field(default=10, alias="DATABASE_POOL_SIZE")
    database_max_overflow: int = Field(default=20, alias="DATABASE_MAX_OVERFLOW")

    @property
    def database_url(self) -> str:
        """Build PostgreSQL connection URL."""
        return f"postgresql://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"

    # Scheduler Configuration
    scheduler_enabled: bool = Field(default=True, alias="SCHEDULER_ENABLED")
    scheduler_leader_lock_ttl: int = Field(default=30, alias="SCHEDULER_LEADER_LOCK_TTL")
    scheduler_heartbeat_interval: int = Field(default=10, alias="SCHEDULER_HEARTBEAT_INTERVAL")
    scheduler_leader_retry_interval: int = Field(default=5, alias="SCHEDULER_LEADER_RETRY_INTERVAL")

    # Polling Job Configuration
    poll_interval_seconds: int = Field(default=10, alias="POLL_INTERVAL_SECONDS")

    # Alarm Evaluation Job Configuration
    alarm_evaluation_interval_seconds: int = Field(default=22, ge=1, alias="ALARM_EVALUATION_INTERVAL_SECONDS")

    # Profile Virtual Point Job Configuration (helpers.profile_points.compute; runs every poll interval)
    # How long after a poll its values are computed, so every device of the site has stored them
    profile_point_settle_seconds: int = Field(default=10, ge=0, alias="PROFILE_POINT_SETTLE_SECONDS")
    # The longest window one run computes for a point; a longer gap is caught up over several runs
    profile_point_max_window_seconds: int = Field(default=86400, ge=1, alias="PROFILE_POINT_MAX_WINDOW_SECONDS")
    # A compute function taking longer is cancelled; the window is retried on the next run
    profile_point_timeout_seconds: float = Field(default=30.0, gt=0, alias="PROFILE_POINT_TIMEOUT_SECONDS")

    # Report Generation Job Configuration (how often queued reports are picked up)
    report_worker_interval_seconds: int = Field(default=5, ge=1, alias="REPORT_WORKER_INTERVAL_SECONDS")
    # How often due report schedules are checked (a scheduled report starts at most this late)
    report_schedule_interval_seconds: int = Field(default=60, ge=5, alias="REPORT_SCHEDULE_INTERVAL_SECONDS")

    # Authentication: bearer tokens (JWT) from an OIDC issuer, checked against its JWKS. Trusting
    # another identity provider (e.g. Keycloak) is only a change of these values.
    # The token's `iss`; its discovery document is <issuer>/.well-known/openid-configuration.
    auth_issuer: str = Field(default="http://intelli-gateway:8000/api", min_length=1, alias="AUTH_ISSUER")
    # The `aud` a token must name to be accepted here.
    auth_audience: str = Field(default="backend-ot", min_length=1, alias="AUTH_AUDIENCE")
    # How long fetched signing keys are used before the JWKS is fetched again (an unknown key id
    # refetches sooner).
    auth_jwks_cache_seconds: int = Field(default=3600, ge=60, alias="AUTH_JWKS_CACHE_SECONDS")

    # Instance identification (scheduler leader identity)
    pod_name: str = Field(default="", alias="POD_NAME")  # Falls back to HOSTNAME if not set


# Global settings instance
settings = Settings()

