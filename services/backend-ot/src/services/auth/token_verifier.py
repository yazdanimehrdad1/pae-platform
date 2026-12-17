"""Bearer token verification against an OIDC issuer's published keys (JWKS).

Standard OIDC: the issuer's discovery document (<issuer>/.well-known/openid-configuration) names
its `jwks_uri`; tokens are JWTs signed with one of those keys (picked by `kid`). Nothing here is
specific to one identity provider, so trusting another (e.g. Keycloak) is only AUTH_ISSUER.

Keys are cached for AUTH_JWKS_CACHE_SECONDS. A token naming an unknown key refetches the JWKS
(the issuer rotated its keys), at most once per AUTH_JWKS_REFETCH_MIN_INTERVAL_SECONDS. If the
keys can't be fetched and none are cached the caller gets a 503, never a pass.
"""

import asyncio
import time
import urllib.request
from collections.abc import Awaitable, Callable
from typing import Protocol
from urllib.parse import urlsplit

import jwt
from pydantic import ValidationError as PydanticValidationError

from config import settings
from constants.auth import (
    AUTH_ALLOWED_ALGORITHMS,
    AUTH_CLOCK_LEEWAY_SECONDS,
    AUTH_DISCOVERY_PATH,
    AUTH_HTTP_MAX_RESPONSE_BYTES,
    AUTH_HTTP_TIMEOUT_SECONDS,
    AUTH_INVALID_TOKEN_MESSAGE,
    AUTH_JWKS_REFETCH_MIN_INTERVAL_SECONDS,
    AUTH_KEYS_UNAVAILABLE_MESSAGE,
    AUTH_REQUIRED_CLAIMS,
)
from logger import get_logger
from schemas.auth import JsonWebKeySet, OidcDiscovery, Principal, TokenClaims
from utils.exceptions import AuthenticationError, ServiceUnavailableError

logger = get_logger(__name__)

# Fetches a URL and returns its body (raises OSError / ValueError on failure).
UrlFetcher = Callable[[str], Awaitable[bytes]]


class TokenVerifier(Protocol):
    """Turns a bearer token into the principal it names, or raises AuthenticationError (401) /
    ServiceUnavailableError (503)."""

    async def verify(self, token: str) -> Principal: ...


class KeyFetchError(Exception):
    """The discovery document or the JWKS could not be fetched or understood."""


def _http_get(url: str) -> bytes:
    if urlsplit(url).scheme not in ("http", "https"):
        raise ValueError(f"Refusing to fetch a non-HTTP URL: {url}")
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=AUTH_HTTP_TIMEOUT_SECONDS) as response:  # http/https only (checked above)
        body: bytes = response.read(AUTH_HTTP_MAX_RESPONSE_BYTES + 1)
    if len(body) > AUTH_HTTP_MAX_RESPONSE_BYTES:
        raise ValueError(f"Response of {url} is larger than {AUTH_HTTP_MAX_RESPONSE_BYTES} bytes")
    return body


async def fetch_url(url: str) -> bytes:
    """GET a URL off the event loop (urllib in a thread)."""
    return await asyncio.to_thread(_http_get, url)


class JwksTokenVerifier:
    """Verifies RS256/ES256 JWTs from one issuer for one audience (see module doc)."""

    def __init__(
        self,
        issuer: str,
        audience: str,
        jwks_cache_seconds: float,
        fetch: UrlFetcher = fetch_url,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._issuer = issuer
        self._audience = audience
        self._jwks_cache_seconds = jwks_cache_seconds
        self._fetch = fetch
        self._clock = clock
        self._jwks_uri: str | None = None
        self._keys: dict[str, jwt.PyJWK] = {}
        self._keys_fetched_at: float | None = None
        self._last_fetch_attempt_at: float | None = None
        self._lock = asyncio.Lock()

    @classmethod
    def from_settings(cls) -> "JwksTokenVerifier":
        return cls(settings.auth_issuer, settings.auth_audience, settings.auth_jwks_cache_seconds)

    async def verify(self, token: str) -> Principal:
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError as err:
            raise self._invalid(f"unreadable header: {err}") from None
        algorithm = header.get("alg")
        if algorithm not in AUTH_ALLOWED_ALGORITHMS:
            raise self._invalid(f"algorithm {algorithm!r} not allowed")
        key_id = header.get("kid")
        if not isinstance(key_id, str) or not key_id:
            raise self._invalid("no key id (kid)")
        signing_key = await self._signing_key(key_id)
        if signing_key is None:
            raise self._invalid(f"unknown key id {key_id!r}")
        if signing_key.algorithm_name != algorithm:
            raise self._invalid(f"key {key_id!r} is not a {algorithm} key")
        try:
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=[algorithm],
                audience=self._audience,
                issuer=self._issuer,
                leeway=AUTH_CLOCK_LEEWAY_SECONDS,
                options={"require": list(AUTH_REQUIRED_CLAIMS)},
            )
            claims = TokenClaims.model_validate(payload)
        except (jwt.PyJWTError, PydanticValidationError) as err:
            raise self._invalid(str(err)) from None
        return Principal.from_claims(claims)

    @staticmethod
    def _invalid(reason: str) -> AuthenticationError:
        logger.info(f"Rejected a bearer token: {reason}")
        return AuthenticationError(AUTH_INVALID_TOKEN_MESSAGE)

    def _keys_fresh(self, now: float) -> bool:
        return self._keys_fetched_at is not None and now - self._keys_fetched_at < self._jwks_cache_seconds

    async def _signing_key(self, key_id: str) -> jwt.PyJWK | None:
        """The cached key with this id; refetches the JWKS when the cache is stale or (rate
        limited) the id is unknown. 503 when no keys can be had at all."""
        if key_id in self._keys and self._keys_fresh(self._clock()):
            return self._keys[key_id]
        async with self._lock:
            now = self._clock()
            if key_id in self._keys and self._keys_fresh(now):
                return self._keys[key_id]  # another request refreshed while we waited
            may_fetch = (
                self._last_fetch_attempt_at is None
                or now - self._last_fetch_attempt_at >= AUTH_JWKS_REFETCH_MIN_INTERVAL_SECONDS
            )
            if may_fetch:
                self._last_fetch_attempt_at = now
                try:
                    await self._refresh_keys()
                    self._keys_fetched_at = now
                except KeyFetchError as err:
                    logger.warning(f"Could not fetch the token issuer's keys: {err}")
            if not self._keys:
                raise ServiceUnavailableError(AUTH_KEYS_UNAVAILABLE_MESSAGE)
            return self._keys.get(key_id)

    async def _fetch_json_document(self, url: str) -> bytes:
        try:
            return await self._fetch(url)
        except (OSError, ValueError) as err:
            raise KeyFetchError(f"GET {url}: {err}") from err

    async def _refresh_keys(self) -> None:
        if self._jwks_uri is None:
            discovery_url = self._issuer.rstrip("/") + AUTH_DISCOVERY_PATH
            body = await self._fetch_json_document(discovery_url)
            try:
                discovery = OidcDiscovery.model_validate_json(body)
            except PydanticValidationError as err:
                raise KeyFetchError(f"bad discovery document at {discovery_url}: {err}") from err
            if discovery.issuer != self._issuer:
                raise KeyFetchError(
                    f"discovery issuer {discovery.issuer!r} is not the configured {self._issuer!r}"
                )
            self._jwks_uri = discovery.jwks_uri
        body = await self._fetch_json_document(self._jwks_uri)
        try:
            key_set = JsonWebKeySet.model_validate_json(body)
        except PydanticValidationError as err:
            raise KeyFetchError(f"bad JWKS at {self._jwks_uri}: {err}") from err
        keys: dict[str, jwt.PyJWK] = {}
        for raw_key in key_set.keys:
            key_id = raw_key.get("kid")
            if not isinstance(key_id, str) or raw_key.get("use", "sig") != "sig":
                continue
            try:
                parsed = jwt.PyJWK(raw_key)
            except jwt.PyJWTError as err:
                logger.warning(f"Skipping JWKS key {key_id!r}: {err}")
                continue
            if parsed.algorithm_name in AUTH_ALLOWED_ALGORITHMS:
                keys[key_id] = parsed
        if not keys:
            raise KeyFetchError(f"no usable RS256/ES256 signing key at {self._jwks_uri}")
        self._keys = keys
