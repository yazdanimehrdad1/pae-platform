"""FastAPI application factory. Every route lives under /api and declares a response_model."""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from optimizer.api.routers import health, scheduling, sizing, tariffs
from optimizer.config import settings
from optimizer.utils.exceptions import (
    BackendOtError,
    BackendOtRefusedError,
    NotFoundError,
    OptimizerError,
    SchedulingInputError,
    SchedulingSolveError,
    SizingInputError,
    StudyNotReadyError,
    TariffInputError,
    TariffInUseError,
)
from optimizer.wiring import Services, build_runtime

# The OpenAPI `info.version` is this service's contract version: bump it for a breaking change
# (see contracts/README.md).
API_VERSION = "0.2.0"
DESCRIPTION = (
    "Planning and optimization for PlusDAS sites: BESS sizing, and the EMS scheduler (a backtest "
    "on history so far)"
)

_STATUS_BY_ERROR: dict[type[OptimizerError], int] = {
    NotFoundError: 404,
    StudyNotReadyError: 422,
    SizingInputError: 422,
    SchedulingInputError: 422,
    SchedulingSolveError: 500,
    TariffInputError: 422,
    TariffInUseError: 409,
    BackendOtRefusedError: 403,
    BackendOtError: 502,
}


async def _optimizer_error(_request: Request, error: Exception) -> JSONResponse:
    status = next((code for kind, code in _STATUS_BY_ERROR.items() if isinstance(error, kind)), 500)
    return JSONResponse(status_code=status, content={"detail": str(error)})


@asynccontextmanager
async def _runtime_lifespan(app: FastAPI) -> AsyncGenerator[None]:
    logging.basicConfig(level=settings.log_level)
    runtime = await build_runtime(settings)
    app.state.services = runtime.services
    try:
        yield
    finally:
        await runtime.aclose()


def create_app(services: Services | None = None) -> FastAPI:
    """With `services` (tests), no lifespan: the app uses them as given."""
    app = FastAPI(
        title="optimizer",
        description=DESCRIPTION,
        version=API_VERSION,
        lifespan=None if services is not None else _runtime_lifespan,
    )
    if services is not None:
        app.state.services = services
    app.add_exception_handler(OptimizerError, _optimizer_error)
    app.include_router(health.router, prefix="/api")
    app.include_router(sizing.router, prefix="/api")
    app.include_router(tariffs.router, prefix="/api")
    app.include_router(scheduling.router, prefix="/api")
    return app


app = create_app()
