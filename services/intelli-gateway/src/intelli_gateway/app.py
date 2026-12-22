"""FastAPI application factory. Every route lives under /api and declares a response_model."""

import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from intelli_gateway.api.middleware.cross_site import cross_site_middleware
from intelli_gateway.api.middleware.request_id import request_id_middleware
from intelli_gateway.api.routers import (
    auth,
    conversations,
    forecast,
    health,
    knowledge,
    load_forecast,
    me,
    oidc,
    security,
    site_profiles,
    sites,
    tools,
    users,
    utility_rates,
)
from intelli_gateway.auth.bootstrap import ensure_configured_accounts
from intelli_gateway.config import Settings, load_settings
from intelli_gateway.services.postgres.database import migrate, wait_for_database
from intelli_gateway.utils.exceptions import (
    ConfigurationError,
    ConflictError,
    ForbiddenError,
    GatewayError,
    InvalidRequestError,
    LLMUnavailableError,
    NotFoundError,
    RateLimitedError,
    UnauthorizedError,
    UpstreamUnavailableError,
)
from intelli_gateway.utils.logger import configure_logging, request_id_var
from intelli_gateway.wiring import Services, build_services

# The OpenAPI `info.version` is this service's contract version: bump it for a breaking change
# (see contracts/README.md).
API_VERSION = "0.9.0"
DESCRIPTION = (
    "AI helper for site engineers: Claude answers questions about a generation site using "
    "read-only tools"
)


logger = logging.getLogger(__name__)


def error_body(error: Exception, status_code: int) -> dict[str, str | None]:
    """What a client sees: the error's public message when it has one (the full detail is
    logged), else its message, which was written for the user (4xx); plus the request id."""
    public = error.public_message if isinstance(error, GatewayError) else None
    if public is not None:
        logger.warning(
            "request_failed",
            extra={
                "fields": {
                    "status": status_code,
                    "error": type(error).__name__,
                    "detail": str(error),
                }
            },
        )
    body: dict[str, str | None] = {
        "detail": public if public is not None else str(error),
        "request_id": request_id_var.get(),
    }
    if isinstance(error, GatewayError) and error.code is not None:
        body["code"] = error.code
    return body


def _error(status_code: int) -> Callable[[Request, Exception], Awaitable[JSONResponse]]:
    async def handler(request: Request, error: Exception) -> JSONResponse:
        del request
        return JSONResponse(status_code=status_code, content=error_body(error, status_code))

    return handler


async def _rate_limited(request: Request, error: Exception) -> JSONResponse:
    del request
    headers: dict[str, str] = {}
    if isinstance(error, RateLimitedError) and error.retry_after_s is not None:
        headers["Retry-After"] = str(error.retry_after_s)
    return JSONResponse(status_code=429, content=error_body(error, 429), headers=headers)


def create_app(settings: Settings | None = None, services: Services | None = None) -> FastAPI:
    """Without `services` they are built at startup (lifespan) from the settings, so importing
    the app or rendering its contract needs no database or backend-ot; a missing DATABASE_URL
    fails the startup. Tests pass their own services (built from tests/doubles/)."""
    settings = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging(settings.log_level)
        services: Services = app.state.services or build_services(settings)
        app.state.services = services
        if services.database is not None:
            await wait_for_database(services.database)
            await migrate(services.database)
        await ensure_configured_accounts(services.auth, settings)
        services.forecast.warn_if_non_commercial()
        services.forecast_job.start()
        services.load_forecast_job.start()
        services.site_profile_job.start()
        services.audit_events_job.start()
        try:
            yield
        finally:
            await services.aclose()

    # The interactive docs and the live schema only locally; the published contract comes from
    # app.openapi() (make contract), which works either way.
    local = settings.deploy_env == "local"
    app = FastAPI(
        title="intelli-gateway",
        description=DESCRIPTION,
        version=API_VERSION,
        lifespan=lifespan,
        docs_url="/docs" if local else None,
        redoc_url="/redoc" if local else None,
        openapi_url="/openapi.json" if local else None,
    )
    app.state.services = services
    app.state.settings = settings
    # Added first, so it runs inside the request id middleware (its 403 carries the id).
    app.middleware("http")(cross_site_middleware)
    app.middleware("http")(request_id_middleware)
    app.add_exception_handler(NotFoundError, _error(404))
    app.add_exception_handler(UnauthorizedError, _error(401))
    app.add_exception_handler(ConflictError, _error(409))
    app.add_exception_handler(ForbiddenError, _error(403))
    app.add_exception_handler(InvalidRequestError, _error(422))
    app.add_exception_handler(LLMUnavailableError, _error(503))
    app.add_exception_handler(UpstreamUnavailableError, _error(503))
    app.add_exception_handler(ConfigurationError, _error(503))
    app.add_exception_handler(RateLimitedError, _rate_limited)
    app.include_router(health.router, prefix="/api")
    app.include_router(oidc.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.include_router(me.router, prefix="/api")
    app.include_router(security.router, prefix="/api")
    app.include_router(users.router, prefix="/api")
    app.include_router(sites.router, prefix="/api")
    app.include_router(conversations.router, prefix="/api")
    app.include_router(site_profiles.router, prefix="/api")
    app.include_router(knowledge.router, prefix="/api")
    app.include_router(tools.router, prefix="/api")
    app.include_router(forecast.router, prefix="/api")
    app.include_router(load_forecast.router, prefix="/api")
    app.include_router(utility_rates.router, prefix="/api")
    return app


app = create_app()
