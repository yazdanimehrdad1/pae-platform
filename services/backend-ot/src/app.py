"""
FastAPI application factory.

Creates and configures the FastAPI app instance with routers, middleware, and lifecycle hooks.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.error_handling import app_error_handler
from api.middleware.audit import record_audit_event
from api.middleware.time_range import validate_time_range

# Router imports
from api.routers import (
    alarms,
    audit_events,
    cloud_links,
    csv_exports,
    device_points,
    device_points_csv,
    device_points_readings,
    devices,
    edge,
    edge_muxes,
    health,
    historian_exports,
    live_stream_raw_registers,
    live_stream_register_snapshot,
    reports,
    site_dashboards,
    site_functions,
    site_profiles,
    sites,
)

# Cache connection imports
from cache.connection import check_redis_health, close_redis_client
from config import settings

# Database connection imports
from db.connection import check_db_health, close_all_db_connections, get_async_engine
from helpers.alarms.profile_sync import sync_all_sites_profile_alarms
from helpers.profile_points.sync import sync_all_sites_profile_points
from logger import get_logger, setup_logging
from scheduler.engine import start_scheduler, stop_scheduler
from services.auth.token_verifier import JwksTokenVerifier, TokenVerifier
from services.modbus.session import shutdown_modbus_executor
from utils.exceptions import AppError

# Setup logging
setup_logging(log_level=settings.log_level)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Manage application startup and shutdown."""
    # --- startup ---
    logger.info("Starting PAE Backend OT")

    # One quick check (it creates the client): Redis is optional for most of the API, and the
    # scheduler retries on its own until Redis answers.
    if await check_redis_health():
        logger.info("Redis cache initialized successfully")
    else:
        logger.warning("Redis unavailable at startup; continuing (the scheduler will retry)")

    try:
        get_async_engine()
        if await check_db_health():
            logger.info("PostgreSQL database initialized successfully (SQLAlchemy)")
        else:
            logger.warning("Database health check failed, but continuing startup")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")

    # Each site gets an alarm row per alarm its profile declares in code (site_profiles).
    try:
        await sync_all_sites_profile_alarms()
    except Exception as e:
        logger.error(f"Failed to sync profile alarms: {e}", exc_info=True)
    # ...and a VIRTUAL point per virtual point it declares (stored by the job profile_point_compute).
    try:
        await sync_all_sites_profile_points()
    except Exception as e:
        logger.error(f"Failed to sync profile virtual points: {e}", exc_info=True)

    await start_scheduler()

    yield

    # --- shutdown ---
    logger.info("Shutting down PAE Backend OT")
    await stop_scheduler()
    shutdown_modbus_executor()
    await close_redis_client()
    await close_all_db_connections()


def create_app(token_verifier: TokenVerifier | None = None) -> FastAPI:
    """
    Create and configure the FastAPI application.

    Args:
        token_verifier: checks the bearer tokens of every /api route but healthz, readyz and
            /api/edge/*; defaults to the AUTH_ISSUER's JWKS (tests pass one with their own key)

    Returns:
        Configured FastAPI app instance
    """
    # The interactive docs and the live schema only locally; the published contract comes from
    # app.openapi() (make contract), which works either way.
    local = settings.deploy_env == "local"
    app = FastAPI(
        title="PAE Backend OT",
        description="Modbus TCP service for polling and storing time-series data",
        version="7.0.0",
        lifespan=lifespan,
        docs_url="/docs" if local else None,
        redoc_url="/redoc" if local else None,
        openapi_url="/openapi.json" if local else None,
    )

    app.state.token_verifier = token_verifier or JwksTokenVerifier.from_settings()
    app.middleware("http")(validate_time_range)
    # Records every authenticated change request (api/middleware/audit.py).
    app.middleware("http")(record_audit_event)
    # One place maps every AppError to its status code and {"detail": {error, message, ...}}.
    app.add_exception_handler(AppError, app_error_handler)

    # Mount routers with /api prefix
    # Every router below requires a bearer token (api/auth.py) except health.router
    # (/healthz, /readyz) and edge.router (the box's own token).
    app.include_router(health.router, prefix="/api", tags=["health"])
    app.include_router(health.probe_router, prefix="/api", tags=["health"])
    app.include_router(devices.router, prefix="/api", tags=["devices"])
    app.include_router(sites.router, prefix="/api", tags=["sites"])
    app.include_router(csv_exports.router, prefix="/api", tags=["csv-exports"])
    app.include_router(device_points.router, prefix="/api", tags=["device-points"])
    app.include_router(device_points_csv.router, prefix="/api", tags=["device-points"])
    app.include_router(device_points_readings.router, prefix="/api", tags=["device-point-readings"])
    app.include_router(historian_exports.router, prefix="/api", tags=["historian-exports"])
    app.include_router(alarms.router, prefix="/api", tags=["alarms"])
    app.include_router(live_stream_raw_registers.router, prefix="/api", tags=["modbus-live-stream-raw-registers"])
    app.include_router(live_stream_register_snapshot.router, prefix="/api", tags=["modbus-live-stream-register-snapshot"])
    app.include_router(site_functions.router, prefix="/api", tags=["site-functions"])
    app.include_router(site_profiles.router, prefix="/api", tags=["site-profiles"])
    app.include_router(reports.router, prefix="/api", tags=["reports"])
    app.include_router(site_dashboards.router, prefix="/api", tags=["site-dashboards"])
    app.include_router(cloud_links.router, prefix="/api", tags=["cloud-links"])
    app.include_router(edge_muxes.router, prefix="/api", tags=["edge-muxes"])
    app.include_router(edge.router, prefix="/api", tags=["edge"])
    app.include_router(audit_events.router, prefix="/api", tags=["audit-events"])

    logger.info("FastAPI application created")
    return app


# Create app instance
app = create_app()

