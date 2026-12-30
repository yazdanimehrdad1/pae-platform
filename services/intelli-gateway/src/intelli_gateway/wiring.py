"""Build the object graph from settings: connectors, tools, LLM client, agent loop, service,
the site profiles (the AI's gate to site data), the PV forecast, the load forecast and the
utility rates.

Runtime always uses real systems: site data from backend-ot, storage in this service's
Postgres (DATABASE_URL is required). Tests pass their doubles (tests/doubles/) as arguments."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncEngine

from intelli_gateway.agent.loop import AgentLoop
from intelli_gateway.agent.service import GatewayService
from intelli_gateway.auth.service import AuthService, SessionSettings
from intelli_gateway.config import Settings
from intelli_gateway.interfaces.ask_limiter import AskLimiter
from intelli_gateway.interfaces.auth_event_log import AuthEventLog
from intelli_gateway.interfaces.conversation_store import ConversationStore
from intelli_gateway.interfaces.forecast_repository import ForecastRepository
from intelli_gateway.interfaces.identity_provider import IdentityProvider
from intelli_gateway.interfaces.knowledge_authoring_store import KnowledgeAuthoringStore
from intelli_gateway.interfaces.knowledge_store import KnowledgeStore
from intelli_gateway.interfaces.llm_client import LLMClient
from intelli_gateway.interfaces.load_forecast_repository import LoadForecastRepository
from intelli_gateway.interfaces.load_history_source import LoadHistorySource
from intelli_gateway.interfaces.login_limiter import LoginLimiter
from intelli_gateway.interfaces.pv_forecast_source import PvForecastSource
from intelli_gateway.interfaces.site_config_source import SiteConfigSource
from intelli_gateway.interfaces.site_data import SiteDataConnector
from intelli_gateway.interfaces.site_profile_store import SiteProfileStore
from intelli_gateway.interfaces.user_data_store import UserDataStore
from intelli_gateway.interfaces.user_store import UserStore
from intelli_gateway.interfaces.utility_rate_source import UtilityRateSource
from intelli_gateway.knowledge.loader import KnowledgeLoader
from intelli_gateway.knowledge.published_store import PublishedKnowledgeStore
from intelli_gateway.knowledge.service import SiteKnowledgeService
from intelli_gateway.load_forecast.service import LoadForecastService, LoadForecastSettings
from intelli_gateway.schemas.ask_limits import AskLimits
from intelli_gateway.services.backend_ot.client import BackendOtClient
from intelli_gateway.services.backend_ot.load_history import BackendOtLoadHistorySource
from intelli_gateway.services.backend_ot.site_config import BackendOtSiteConfigSource
from intelli_gateway.services.backend_ot.site_data import BackendOtSiteDataConnector
from intelli_gateway.services.claude.client import AnthropicLLMClient
from intelli_gateway.services.identity.local_provider import LocalIdentityProvider
from intelli_gateway.services.identity.signing_keys import load_signing_key, local_signing_key
from intelli_gateway.services.postgres.ask_limiter import PostgresAskLimiter
from intelli_gateway.services.postgres.auth_event_log import PostgresAuthEventLog
from intelli_gateway.services.postgres.conversation_store import PostgresConversationStore
from intelli_gateway.services.postgres.database import create_database_engine
from intelli_gateway.services.postgres.forecast_repository import PostgresForecastRepository
from intelli_gateway.services.postgres.knowledge_authoring_store import (
    PostgresKnowledgeAuthoringStore,
)
from intelli_gateway.services.postgres.load_forecast_repository import (
    PostgresLoadForecastRepository,
)
from intelli_gateway.services.postgres.login_limiter import PostgresLoginLimiter
from intelli_gateway.services.postgres.site_profile_store import PostgresSiteProfileStore
from intelli_gateway.services.postgres.user_data_store import PostgresUserDataStore
from intelli_gateway.services.postgres.user_store import PostgresUserStore
from intelli_gateway.services.urdb.client import UrdbClient
from intelli_gateway.site_profile.gate import ApprovedSiteDataConnector
from intelli_gateway.site_profile.service import SiteProfileService
from intelli_gateway.solar_forecast.registry import build_sources
from intelli_gateway.solar_forecast.service import ForecastService, ForecastSettings
from intelli_gateway.tools.base import ToolDefinition
from intelli_gateway.tools.catalog import build_local_tools
from intelli_gateway.tools.common import SiteToolLimits
from intelli_gateway.tools.forecast_tools import build_forecast_tools
from intelli_gateway.tools.load_forecast_tools import build_load_forecast_tools
from intelli_gateway.tools.local_provider import LocalToolProvider
from intelli_gateway.user_data.service import UserDataService
from intelli_gateway.utility_rates.service import UtilityRateService
from intelli_gateway.utils.exceptions import ConfigurationError
from intelli_gateway.utils.refresh_job import (
    RefreshJob,
    audit_events_prune_job,
    forecast_refresh_job,
    site_profile_sync_job,
)

# Added to AGENT_TIMEOUT_S for an ask's lease: loading the knowledge and saving the turn.
ASK_LEASE_MARGIN_S = 60


@dataclass
class Services:
    gateway: GatewayService
    site_data: SiteDataConnector
    llm: LLMClient
    forecast: ForecastService
    forecast_job: RefreshJob
    load_forecast: LoadForecastService
    load_forecast_job: RefreshJob
    auth: AuthService
    # Deletes auth events past their retention (30 days), daily.
    audit_events_job: RefreshJob
    identity: IdentityProvider
    user_data: UserDataService
    site_profiles: SiteProfileService
    site_profile_job: RefreshJob
    knowledge: SiteKnowledgeService
    utility_rates: UtilityRateService
    # This service's Postgres (None only when tests passed every store). Migrated at startup.
    database: AsyncEngine | None = None
    backend_ot_client: BackendOtClient | None = None

    async def aclose(self) -> None:
        await self.forecast_job.stop()
        await self.load_forecast_job.stop()
        await self.site_profile_job.stop()
        await self.audit_events_job.stop()
        await self.llm.aclose()
        await self.site_data.aclose()
        await self.forecast.aclose()
        await self.load_forecast.aclose()
        await self.utility_rates.aclose()
        if self.database is not None:
            await self.database.dispose()  # safe after the forecast repository disposed it
        if self.backend_ot_client is not None:
            await self.backend_ot_client.aclose()


def _backend_ot_client(settings: Settings, identity: IdentityProvider) -> BackendOtClient:
    return BackendOtClient(
        base_url=settings.backend_ot_url,
        timeout_s=settings.backend_ot_timeout_s,
        attempts=settings.backend_ot_retries,
        access_token=identity.service_token,
    )


def build_identity(settings: Settings, clock: Callable[[], datetime]) -> IdentityProvider:
    """The token issuer: signs with JWT_SIGNING_KEY (required outside local; locally, when
    unset, a key generated once into LOCAL_JWT_KEY_FILE) and still publishes
    JWT_PREVIOUS_SIGNING_KEY."""
    if settings.jwt_signing_key is None:
        if settings.deploy_env != "local":
            raise ConfigurationError("JWT_SIGNING_KEY is required outside local")
        key = local_signing_key(settings.local_jwt_key_file)
    else:
        key = load_signing_key(settings.jwt_signing_key.get_secret_value())
    previous = []
    if settings.jwt_previous_signing_key is not None:
        previous.append(load_signing_key(settings.jwt_previous_signing_key.get_secret_value()))
    return LocalIdentityProvider(settings.auth_token_issuer, key, clock, previous_keys=previous)


def _database(settings: Settings) -> AsyncEngine:
    if settings.database_url is None:
        raise ConfigurationError(
            "DATABASE_URL is required: users, site profiles and forecasts are stored in this "
            "service's Postgres"
        )
    return create_database_engine(settings.database_url.get_secret_value())


def build_services(
    settings: Settings,
    llm: LLMClient | None = None,
    site_data: SiteDataConnector | None = None,
    knowledge_store: KnowledgeStore | None = None,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    site_configs: SiteConfigSource | None = None,
    forecast_sources: Sequence[PvForecastSource] | None = None,
    forecast_repository: ForecastRepository | None = None,
    load_history: LoadHistorySource | None = None,
    load_forecast_repository: LoadForecastRepository | None = None,
    user_store: UserStore | None = None,
    user_data_store: UserDataStore | None = None,
    site_profile_store: SiteProfileStore | None = None,
    knowledge_authoring_store: KnowledgeAuthoringStore | None = None,
    conversation_store: ConversationStore | None = None,
    ask_limiter: AskLimiter | None = None,
    login_limiter: LoginLimiter | None = None,
    identity: IdentityProvider | None = None,
    auth_events: AuthEventLog | None = None,
    utility_rate_source: UtilityRateSource | None = None,
) -> Services:
    identity = identity or build_identity(settings, clock)
    # One backend-ot client for every backend-ot reader (none when tests passed both readers).
    backend_ot = None
    if site_data is None or site_configs is None or load_history is None:
        backend_ot = _backend_ot_client(settings, identity)
    # The ungated connector: only the site profile service reads it directly.
    source_data = site_data
    if source_data is None:
        assert backend_ot is not None
        source_data = BackendOtSiteDataConnector(
            backend_ot,
            stale_after_s=settings.data_stale_after_s,
            catalog_ttl_s=settings.backend_ot_catalog_ttl_s,
            clock=clock,
        )
    if site_configs is None:
        assert backend_ot is not None
        site_configs = BackendOtSiteConfigSource(backend_ot)
    if load_history is None:
        assert backend_ot is not None
        load_history = BackendOtLoadHistorySource(backend_ot)
    llm = llm or AnthropicLLMClient(settings)

    database: AsyncEngine | None = None
    if (
        forecast_repository is None
        or load_forecast_repository is None
        or user_store is None
        or user_data_store is None
        or site_profile_store is None
        or knowledge_authoring_store is None
        or conversation_store is None
        or ask_limiter is None
        or login_limiter is None
        or auth_events is None
    ):
        database = _database(settings)
        forecast_repository = forecast_repository or PostgresForecastRepository(database)
        load_forecast_repository = load_forecast_repository or PostgresLoadForecastRepository(
            database
        )
        user_store = user_store or PostgresUserStore(database)
        user_data_store = user_data_store or PostgresUserDataStore(database)
        site_profile_store = site_profile_store or PostgresSiteProfileStore(database)
        knowledge_authoring_store = knowledge_authoring_store or PostgresKnowledgeAuthoringStore(
            database
        )
        conversation_store = conversation_store or PostgresConversationStore(database)
        ask_limiter = ask_limiter or PostgresAskLimiter(database)
        login_limiter = login_limiter or PostgresLoginLimiter(database)
        auth_events = auth_events or PostgresAuthEventLog(database)
    user_data = UserDataService(user_data_store, clock)
    site_profiles = SiteProfileService(
        site_profile_store, source_data, clock, cache_ttl_s=settings.site_profile_cache_ttl_s
    )
    site_profile_job = site_profile_sync_job(
        site_profiles, settings.site_profile_sync_interval_minutes
    )
    # The AI (tools, the agent service) reads only approved sites, devices and points.
    site_data = ApprovedSiteDataConnector(source_data, site_profiles)
    # Engineer knowledge: admins edit drafts and publish; the AI reads the published version.
    knowledge = SiteKnowledgeService(
        knowledge_authoring_store,
        site_profiles,
        clock,
        cache_ttl_s=settings.site_profile_cache_ttl_s,
    )
    knowledge_store = knowledge_store or PublishedKnowledgeStore(knowledge, site_profiles)
    auth = AuthService(
        user_store,
        clock,
        SessionSettings(),
        demo_email=settings.demo_user_email,
        login_limiter=login_limiter,
        events=auth_events,
    )
    forecast = ForecastService(
        sites=site_configs,
        sources=forecast_sources or build_sources(settings, clock),
        repository=forecast_repository,
        settings=ForecastSettings(
            enabled=settings.forecast_enabled,
            horizon_hours=settings.forecast_horizon_hours,
            resolution_minutes=settings.forecast_resolution_minutes,
            refresh_interval_minutes=settings.forecast_fetch_interval_minutes,
            retention_days=settings.forecast_retention_days,
        ),
        clock=clock,
    )
    forecast_job = forecast_refresh_job(
        forecast,
        settings.forecast_fetch_interval_minutes if settings.forecast_enabled else 0,
    )

    load_forecast = LoadForecastService(
        history=load_history,
        repository=load_forecast_repository,
        settings=LoadForecastSettings(
            enabled=settings.load_forecast_enabled,
            horizon_hours=settings.load_forecast_horizon_hours,
            lookback_days=settings.load_forecast_lookback_days,
            weekday_days=settings.load_forecast_weekday_days,
            weekend_days=settings.load_forecast_weekend_days,
            retention_days=settings.load_forecast_retention_days,
        ),
        clock=clock,
    )
    load_forecast_job = forecast_refresh_job(
        load_forecast,
        settings.load_forecast_refresh_interval_minutes if settings.load_forecast_enabled else 0,
        name="load-forecast",
    )

    tools: list[ToolDefinition] = build_local_tools(
        site_data,
        knowledge_store,
        SiteToolLimits(
            max_rows=settings.tool_max_rows,
            history_samples=settings.tool_history_samples,
            history_max_days=settings.tool_history_max_days,
            max_text_chars=settings.tool_max_output_chars,
            series_max_hours=settings.tool_series_max_hours,
            series_interval_minutes=settings.tool_series_interval_minutes,
        ),
    )
    if settings.forecast_enabled:
        tools += build_forecast_tools(forecast, clock)
    if settings.load_forecast_enabled:
        tools += build_load_forecast_tools(load_forecast, clock)
    provider = LocalToolProvider(tools, max_output_chars=settings.tool_max_output_chars)

    gateway = GatewayService(
        site_data=site_data,
        knowledge=KnowledgeLoader(knowledge_store, llm, settings.knowledge_token_warn),
        conversations=conversation_store,
        tools=provider,
        loop=AgentLoop(
            llm,
            provider,
            max_iterations=settings.agent_max_iterations,
            timeout_s=settings.agent_timeout_s,
        ),
        ask_limiter=ask_limiter,
        ask_limits=AskLimits(
            quota_per_hour=settings.ask_quota_per_hour,
            # Longer than an ask can run (the agent timeout, plus loading knowledge and saving).
            lease=timedelta(seconds=settings.agent_timeout_s + ASK_LEASE_MARGIN_S),
        ),
        history_max_turns=settings.agent_history_max_turns,
        clock=clock,
    )
    if utility_rate_source is None and settings.urdb_api_key is not None:
        utility_rate_source = UrdbClient(
            base_url=settings.urdb_base_url,
            api_key=settings.urdb_api_key,
            timeout_s=settings.urdb_timeout_s,
            attempts=settings.urdb_retries,
            clock=clock,
        )
    utility_rates = UtilityRateService(utility_rate_source, clock)
    return Services(
        gateway=gateway,
        site_data=site_data,
        llm=llm,
        forecast=forecast,
        forecast_job=forecast_job,
        load_forecast=load_forecast,
        load_forecast_job=load_forecast_job,
        auth=auth,
        audit_events_job=audit_events_prune_job(auth),
        identity=identity,
        user_data=user_data,
        site_profiles=site_profiles,
        site_profile_job=site_profile_job,
        knowledge=knowledge,
        utility_rates=utility_rates,
        database=database,
        backend_ot_client=backend_ot,
    )
