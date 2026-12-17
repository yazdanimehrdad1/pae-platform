"""The local identity provider: this service signs the access tokens itself (RS256) and
publishes its public keys (JWKS) and an OIDC discovery document, in the shape Keycloak uses, so
verifiers (backend-ot) don't depend on which issuer they trust.

Claims: iss, sub, aud, azp, exp, iat, nbf, jti, sid, roles (a flat list), site_access ("all" |
"granted") and site_ids (the granted sites).
"""

import secrets
from collections.abc import Callable, Sequence
from datetime import datetime
from typing import Any

import jwt

from intelli_gateway.constants.auth import (
    AUTH_SERVICE_CLIENT_ID,
    AUTH_SERVICE_ROLE,
    AUTH_SERVICE_SUBJECT,
    AUTH_SERVICE_TOKEN_REFRESH_MARGIN,
    AUTH_TOKEN_ALGORITHM,
    AUTH_TOKEN_AUDIENCES,
    AUTH_TOKEN_TTL,
    AUTH_WEB_CLIENT_ID,
)
from intelli_gateway.schemas.tokens import TokenSubject
from intelli_gateway.services.identity.signing_keys import SigningKey

DISCOVERY_PATH = "/.well-known/openid-configuration"
JWKS_PATH = "/.well-known/jwks.json"


class LocalIdentityProvider:
    def __init__(
        self,
        issuer: str,
        signing_key: SigningKey,
        clock: Callable[[], datetime],
        previous_keys: Sequence[SigningKey] = (),
        audiences: Sequence[str] = AUTH_TOKEN_AUDIENCES,
    ) -> None:
        self._issuer = issuer.rstrip("/")
        self._key = signing_key
        # Still published (a rotation: tokens they signed stay verifiable until they expire).
        self._previous_keys = tuple(previous_keys)
        self._clock = clock
        self._audiences = list(audiences)
        self._service_token: tuple[str, datetime] | None = None

    @property
    def issuer(self) -> str:
        return self._issuer

    def access_token(self, subject: TokenSubject) -> str:
        claims: dict[str, Any] = {
            "sub": str(subject.user_id),
            "azp": AUTH_WEB_CLIENT_ID,
            "sid": subject.session_id,
            "roles": list(subject.roles),
            "site_access": subject.site_access,
            "site_ids": list(subject.site_ids),
        }
        return self._sign(claims)[0]

    def service_token(self) -> str:
        now = self._clock()
        if self._service_token is not None:
            token, expires_at = self._service_token
            if expires_at - now > AUTH_SERVICE_TOKEN_REFRESH_MARGIN:
                return token
        claims: dict[str, Any] = {
            "sub": AUTH_SERVICE_SUBJECT,
            "azp": AUTH_SERVICE_CLIENT_ID,
            "roles": [AUTH_SERVICE_ROLE],
            "site_access": "all",
            "site_ids": [],
        }
        self._service_token = self._sign(claims)
        return self._service_token[0]

    def jwks(self) -> dict[str, Any]:
        return {"keys": [key.public_jwk() for key in (self._key, *self._previous_keys)]}

    def discovery(self) -> dict[str, Any]:
        return {
            "issuer": self._issuer,
            "jwks_uri": f"{self._issuer}{JWKS_PATH}",
            "id_token_signing_alg_values_supported": [AUTH_TOKEN_ALGORITHM],
            "subject_types_supported": ["public"],
            "response_types_supported": [],
            "claims_supported": [
                "iss",
                "sub",
                "aud",
                "azp",
                "exp",
                "iat",
                "nbf",
                "jti",
                "sid",
                "roles",
                "site_access",
                "site_ids",
            ],
        }

    def _sign(self, claims: dict[str, Any]) -> tuple[str, datetime]:
        now = self._clock()
        expires_at = now + AUTH_TOKEN_TTL
        payload = {
            **claims,
            "iss": self._issuer,
            "aud": self._audiences,
            "iat": int(now.timestamp()),
            "nbf": int(now.timestamp()),
            "exp": int(expires_at.timestamp()),
            "jti": secrets.token_urlsafe(16),
        }
        token = jwt.encode(
            payload,
            self._key.private_key,
            algorithm=AUTH_TOKEN_ALGORITHM,
            headers={"kid": self._key.kid, "typ": "JWT"},
        )
        return token, expires_at
