"""FastAPI dependencies: the wired services and the caller's access token."""

from fastapi import Header, Request

from optimizer.scheduling.service import SchedulingService
from optimizer.sizing.service import SizingService
from optimizer.tariffs.service import TariffService
from optimizer.wiring import Services


def get_sizing_service(request: Request) -> SizingService:
    services: Services = request.app.state.services
    return services.sizing


def get_scheduling_service(request: Request) -> SchedulingService:
    services: Services = request.app.state.services
    return services.scheduling


def get_tariff_service(request: Request) -> TariffService:
    services: Services = request.app.state.services
    return services.tariffs


def get_access_token(authorization: str | None = Header(default=None)) -> str | None:
    """The bearer token nginx put on the request (the logged-in user's), passed on to backend-ot.
    This service doesn't check it: backend-ot does, on every read."""
    if authorization is None:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer":
        return None
    return token.strip() or None
