"""FastAPI dependencies: the wired services and the caller's access token."""

from fastapi import Header, Request

from optimizer.sizing.service import SizingService
from optimizer.wiring import Services


def get_sizing_service(request: Request) -> SizingService:
    services: Services = request.app.state.services
    return services.sizing


def get_access_token(authorization: str | None = Header(default=None)) -> str | None:
    """The bearer token nginx put on the request (the logged-in user's), passed on to backend-ot.
    This service doesn't check it: backend-ot does, on every read."""
    if authorization is None:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer":
        return None
    return token.strip() or None
