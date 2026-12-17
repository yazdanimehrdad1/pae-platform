"""Time-based one-time passwords (RFC 6238 over RFC 4226 HOTP), as authenticator apps (Google
Authenticator, Microsoft Authenticator, 1Password, ...) compute them: HMAC-SHA1, 6 digits, 30 s.
Standard library only."""

import base64
import hashlib
import hmac
import secrets
import struct
from datetime import datetime
from urllib.parse import quote, urlencode

from intelli_gateway.constants.auth import (
    AUTH_TOTP_ALLOWED_DRIFT_STEPS,
    AUTH_TOTP_DIGITS,
    AUTH_TOTP_ISSUER,
    AUTH_TOTP_PERIOD_SECONDS,
    AUTH_TOTP_SECRET_BYTES,
)


def new_secret() -> str:
    """A random secret, base32 without padding (what apps expect to be typed or scanned)."""
    return base64.b32encode(secrets.token_bytes(AUTH_TOTP_SECRET_BYTES)).decode("ascii").rstrip("=")


def provisioning_uri(secret: str, account: str) -> str:
    """The otpauth:// URI an authenticator app reads (from a QR code or a link)."""
    label = quote(f"{AUTH_TOTP_ISSUER}:{account}")
    query = urlencode(
        {
            "secret": secret,
            "issuer": AUTH_TOTP_ISSUER,
            "algorithm": "SHA1",
            "digits": AUTH_TOTP_DIGITS,
            "period": AUTH_TOTP_PERIOD_SECONDS,
        }
    )
    return f"otpauth://totp/{label}?{query}"


def time_step(at: datetime) -> int:
    return int(at.timestamp()) // AUTH_TOTP_PERIOD_SECONDS


def code_at(secret: str, step: int) -> str:
    key = base64.b32decode(secret + "=" * (-len(secret) % 8), casefold=True)
    digest = hmac.new(key, struct.pack(">Q", step), hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    value = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(value % 10**AUTH_TOTP_DIGITS).zfill(AUTH_TOTP_DIGITS)


def matching_step(secret: str, code: str, at: datetime) -> int | None:
    """The time step whose code is `code` (now, or one step either side), else None. Compared in
    constant time; the caller still refuses a step already used."""
    typed = "".join(code.split())
    if len(typed) != AUTH_TOTP_DIGITS or not typed.isdigit():
        return None
    now = time_step(at)
    matched: int | None = None
    for step in range(now - AUTH_TOTP_ALLOWED_DRIFT_STEPS, now + AUTH_TOTP_ALLOWED_DRIFT_STEPS + 1):
        if hmac.compare_digest(code_at(secret, step), typed):
            matched = step
    return matched
