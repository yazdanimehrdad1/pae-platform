"""Service configuration (pydantic-settings), read from the environment and this service's .env.

This is the only place configuration is read. The Claude model name lives here and nowhere else.
"""

import tempfile
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, SecretStr, ValidationInfo, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from intelli_gateway.schemas.users import BOOTSTRAP_ADMIN_EMAIL, DEMO_EMAIL

# services/intelli-gateway/.env, anchored to this file so it loads the same way from any CWD.
# Never a parent directory's .env.
SERVICE_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

Effort = Literal["low", "medium", "high", "xhigh", "max"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=SERVICE_ENV_FILE, env_file_encoding="utf-8", extra="ignore", populate_by_name=True
    )

    # Where the service runs: local (laptop, tests), dev or prod (the clouds; deploy.sh sets it).
    # Outside local: no /docs, /redoc or /openapi.json, and AUTH_DEV_HEADERS refuses to start.
    deploy_env: Literal["local", "dev", "prod"] = Field(default="local", alias="DEPLOY_ENV")

    api_host: str = Field(default="127.0.0.1", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # --- Claude (all calls go through services/claude/client.py) ---
    # Unset is allowed: the SDK then falls back to other credential sources (e.g. `ant auth login`).
    anthropic_api_key: SecretStr | None = Field(default=None, alias="ANTHROPIC_API_KEY")
    claude_model: str = Field(default="claude-opus-5-5", alias="CLAUDE_MODEL")
    claude_effort: Effort = Field(default="high", alias="CLAUDE_EFFORT")
    claude_max_tokens: int = Field(default=16000, gt=0, alias="CLAUDE_MAX_TOKENS")
    # Per-request HTTP timeout to the Claude API, in seconds.
    claude_request_timeout_s: float = Field(default=120.0, gt=0, alias="CLAUDE_REQUEST_TIMEOUT_S")
    # Server-side refusal fallback (`fallbacks: "default"`). Claude API only; not on Bedrock,
    # Vertex or Foundry.
    claude_refusal_fallback: bool = Field(default=True, alias="CLAUDE_REFUSAL_FALLBACK")

    # --- Agent loop ---
    agent_max_iterations: int = Field(default=10, ge=1, alias="AGENT_MAX_ITERATIONS")
    agent_timeout_s: float = Field(default=180.0, gt=0, alias="AGENT_TIMEOUT_S")
    # Earlier questions of a conversation sent to Claude with a new one (each with its answer and
    # tool calls). Older ones stay saved and shown, but Claude no longer sees them.
    agent_history_max_turns: int = Field(default=10, ge=0, alias="AGENT_HISTORY_MAX_TURNS")
    # Per user, shared by every instance (Postgres): at most this many asks in any rolling hour
    # (0 = no hourly limit), and always one ask running at a time. Over it, /ask answers 429.
    ask_quota_per_hour: int = Field(default=30, ge=0, alias="ASK_QUOTA_PER_HOUR")

    # --- Site knowledge ---
    # Above this many tokens, a warning is logged: the signal to add search/RAG.
    knowledge_token_warn: int = Field(default=150_000, gt=0, alias="KNOWLEDGE_TOKEN_WARN")

    # --- Tool output bounds ---
    tool_max_output_chars: int = Field(default=20_000, gt=0, alias="TOOL_MAX_OUTPUT_CHARS")
    tool_max_rows: int = Field(default=50, gt=0, alias="TOOL_MAX_ROWS")
    tool_history_samples: int = Field(default=12, ge=2, alias="TOOL_HISTORY_SAMPLES")
    tool_history_max_days: int = Field(default=31, gt=0, alias="TOOL_HISTORY_MAX_DAYS")
    # Series site functions: the longest window, and the default resolution's interval (the
    # first reading of each; the AI may ask for every reading instead). Longer periods: a
    # function that computes the answer.
    tool_series_max_hours: int = Field(default=6, gt=0, alias="TOOL_SERIES_MAX_HOURS")
    tool_series_interval_minutes: int = Field(
        default=15, ge=1, le=60, alias="TOOL_SERIES_INTERVAL_MINUTES"
    )
    # A point with no new reading for longer than this is flagged stale (device not reporting).
    data_stale_after_s: float = Field(default=600, gt=0, alias="DATA_STALE_AFTER_S")

    # --- backend-ot (all site data; every call is in services/backend_ot/) ---
    backend_ot_url: str = Field(default="http://localhost:8000", alias="BACKEND_OT_URL")
    backend_ot_timeout_s: float = Field(default=10.0, gt=0, alias="BACKEND_OT_TIMEOUT_S")
    backend_ot_retries: int = Field(default=3, ge=1, alias="BACKEND_OT_RETRIES")
    # How long the device and point catalog of a site is cached.
    backend_ot_catalog_ttl_s: float = Field(default=60, ge=0, alias="BACKEND_OT_CATALOG_TTL_S")

    # --- Site profiles (site_profile/; docs/KNOWLEDGE_PLAN.md) ---
    # The AI always sees only sites a site admin approved, and only their approved devices and
    # points (no setting turns that off).
    # How often backend-ot is read for pending changes (also at startup). 0 disables the job
    # (sync only through POST /api/v1/site-profiles/sync).
    site_profile_sync_interval_minutes: int = Field(
        default=15, ge=0, alias="SITE_PROFILE_SYNC_INTERVAL_MINUTES"
    )
    # How long a site's approved view is cached per instance (an approval here drops it at once).
    site_profile_cache_ttl_s: float = Field(default=30, ge=0, alias="SITE_PROFILE_CACHE_TTL_S")

    # --- Database (this service's own Postgres) ---
    # Required to start: users, site profiles and forecasts live there (startup fails with a
    # ConfigurationError without it). In the dev stack compose sets it.
    database_url: SecretStr | None = Field(default=None, alias="DATABASE_URL")

    # --- Users and login (auth/) ---
    # Dev only: a request without a session cookie is taken from the X-User-Id / X-Roles /
    # X-Site-Ids headers (or the dev user). Off = every /api/v1 route except login needs a session.
    # Off by default (and in the cloud): web-plusdas logs in. Tests and host experiments turn it on.
    auth_dev_headers: bool = Field(default=False, alias="AUTH_DEV_HEADERS")
    # Sessions end after 8 hours without use and 7 days after login (constants/auth.py).
    # true once the site is served over HTTPS: the browser then sends the cookie only over HTTPS.
    session_cookie_secure: bool = Field(default=False, alias="SESSION_COOKIE_SECURE")
    # A fresh environment's first admin: created at startup while there are no users at all (the
    # cloud deploy writes the password from Secret Manager). That admin adds the others in the UI.
    bootstrap_admin_email: str = Field(default=BOOTSTRAP_ADMIN_EMAIL, alias="BOOTSTRAP_ADMIN_EMAIL")
    bootstrap_admin_password: SecretStr | None = Field(
        default=None, alias="BOOTSTRAP_ADMIN_PASSWORD"
    )
    # The demo login (the local stack and the dev cloud; never prod): when set, startup keeps a
    # demo_user_email engineer account with this password. Nobody can change its password from
    # inside it (many people share it).
    demo_user_password: SecretStr | None = Field(default=None, alias="DEMO_USER_PASSWORD")
    demo_user_email: str = Field(default=DEMO_EMAIL, alias="DEMO_USER_EMAIL")

    # --- Access tokens (services/identity/): the JWT nginx forwards to backend-ot ---
    # The `iss` claim and the base of the discovery and JWKS URLs: this service's API as the
    # verifiers reach it (backend-ot's AUTH_ISSUER must be the same string).
    auth_token_issuer: str = Field(
        default="http://intelli-gateway:8000/api", alias="AUTH_TOKEN_ISSUER"
    )
    # The RSA private key tokens are signed with: a base64-encoded PEM (one line). Required
    # outside local (the cloud deploy writes it from Secret Manager); locally, a key is generated
    # at startup when unset (tokens then stop verifying after a restart until verifiers refetch).
    jwt_signing_key: SecretStr | None = Field(default=None, alias="JWT_SIGNING_KEY")
    # Local only, without JWT_SIGNING_KEY: where the generated key is kept (created mode 600).
    local_jwt_key_file: Path = Field(
        default=Path(tempfile.gettempdir()) / "intelli-gateway-jwt-signing-key.pem",
        alias="LOCAL_JWT_KEY_FILE",
    )
    # The key before the last rotation: still published, so its tokens verify until they expire.
    jwt_previous_signing_key: SecretStr | None = Field(
        default=None, alias="JWT_PREVIOUS_SIGNING_KEY"
    )

    # --- PV forecast (solar_forecast/; sources in services/<name>/) ---
    forecast_enabled: bool = Field(default=True, alias="FORECAST_ENABLED")
    # A registered source name (solar_forecast/registry.py): open_meteo.
    forecast_source: str = Field(default="open_meteo", alias="FORECAST_SOURCE")
    # Tried in order when the primary fails; comma-separated, empty = no fallback.
    forecast_fallback_sources: Annotated[tuple[str, ...], NoDecode] = Field(
        default=(), alias="FORECAST_FALLBACK_SOURCES"
    )
    forecast_horizon_hours: int = Field(default=72, ge=1, le=384, alias="FORECAST_HORIZON_HOURS")
    forecast_resolution_minutes: Literal[15, 60] = Field(
        default=15, alias="FORECAST_RESOLUTION_MINUTES"
    )
    # The refresh job runs at startup, then every this many minutes. 0 disables the job
    # (refresh only through POST /api/v1/forecast/refresh).
    forecast_fetch_interval_minutes: int = Field(
        default=15, ge=0, alias="FORECAST_FETCH_INTERVAL_MINUTES"
    )
    forecast_retention_days: int = Field(default=7, ge=1, alias="FORECAST_RETENTION_DAYS")

    # --- load forecast (load_forecast/; similar-day profile of the admin-chosen point) ---
    load_forecast_enabled: bool = Field(default=True, alias="LOAD_FORECAST_ENABLED")
    load_forecast_horizon_hours: int = Field(
        default=72, ge=1, le=240, alias="LOAD_FORECAST_HORIZON_HOURS"
    )
    # The refresh job runs at startup, then every this many minutes; 0 disables the job.
    load_forecast_refresh_interval_minutes: int = Field(
        default=60, ge=0, alias="LOAD_FORECAST_REFRESH_INTERVAL_MINUTES"
    )
    # History read per refresh; it must hold the weekdays and weekend days averaged below.
    load_forecast_lookback_days: int = Field(
        default=28, ge=1, le=90, alias="LOAD_FORECAST_LOOKBACK_DAYS"
    )
    load_forecast_weekday_days: int = Field(default=10, ge=1, alias="LOAD_FORECAST_WEEKDAY_DAYS")
    load_forecast_weekend_days: int = Field(default=4, ge=1, alias="LOAD_FORECAST_WEEKEND_DAYS")
    load_forecast_retention_days: int = Field(default=7, ge=1, alias="LOAD_FORECAST_RETENTION_DAYS")

    # Open-Meteo (services/open_meteo/). Hosted free API: non-commercial use only. Point the URL
    # at https://customer-api.open-meteo.com (with a key) or a self-hosted server for production.
    open_meteo_base_url: str = Field(
        default="https://api.open-meteo.com", alias="OPEN_METEO_BASE_URL"
    )
    open_meteo_api_key: SecretStr | None = Field(default=None, alias="OPEN_METEO_API_KEY")
    open_meteo_timeout_s: float = Field(default=15.0, gt=0, alias="OPEN_METEO_TIMEOUT_S")
    open_meteo_retries: int = Field(default=3, ge=1, alias="OPEN_METEO_RETRIES")
    # The free tier allows 600 requests a minute and 10,000 a day.
    open_meteo_max_calls_per_minute: int = Field(
        default=500, ge=1, alias="OPEN_METEO_MAX_CALLS_PER_MINUTE"
    )

    # OpenEI's Utility Rate Database (services/urdb/): electricity tariffs for the BESS sizing
    # page. Free key: https://openei.org/services/api/signup. Unset: the utility-rate routes
    # answer 503 "not set up".
    urdb_base_url: str = Field(
        default="https://api.openei.org/utility_rates", alias="URDB_BASE_URL"
    )
    urdb_api_key: SecretStr | None = Field(default=None, alias="URDB_API_KEY")
    urdb_timeout_s: float = Field(default=30.0, gt=0, alias="URDB_TIMEOUT_S")
    urdb_retries: int = Field(default=2, ge=1, alias="URDB_RETRIES")

    @field_validator("bootstrap_admin_email", "demo_user_email", mode="before")
    @classmethod
    def _default_when_empty(cls, value: object, info: ValidationInfo) -> object:
        # The cloud compose passes these from config/<env>.env; one left out arrives empty.
        if isinstance(value, str) and not value.strip():
            return cls.model_fields[info.field_name or ""].default
        return value

    @field_validator("urdb_api_key", mode="before")
    @classmethod
    def _no_empty_key(cls, value: object) -> object:
        # An empty URDB_API_KEY= (compose or a cloud env line) means "not set up", not a key.
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def _dev_headers_only_locally(self) -> "Settings":
        # The X-User-Id / X-Roles headers let any caller claim any user and role.
        if self.auth_dev_headers and self.deploy_env != "local":
            raise ValueError(
                f"AUTH_DEV_HEADERS must be off outside local (DEPLOY_ENV={self.deploy_env})"
            )
        return self

    @field_validator("forecast_fallback_sources", mode="before")
    @classmethod
    def _split_sources(cls, value: object) -> object:
        if isinstance(value, str):
            return tuple(name.strip() for name in value.split(",") if name.strip())
        return value


def load_settings() -> Settings:
    return Settings()
