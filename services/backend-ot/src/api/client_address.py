"""The caller's network address, as nginx reports it."""

from fastapi import Request

from constants.audit import AUDIT_CLIENT_IP_HEADER, AUDIT_CLIENT_IP_MAX_LENGTH


def client_ip(request: Request) -> str | None:
    """X-Real-IP (set by nginx to the client's address), else the peer's address."""
    forwarded = request.headers.get(AUDIT_CLIENT_IP_HEADER, "").strip()
    if forwarded:
        return forwarded[:AUDIT_CLIENT_IP_MAX_LENGTH]
    return request.client.host if request.client is not None else None
