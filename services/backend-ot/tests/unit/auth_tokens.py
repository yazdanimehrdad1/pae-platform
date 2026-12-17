"""Bearer tokens for tests: a test signing key, a fake issuer serving its JWKS (no network), a
verifier trusting it, and `mint_token` for any role, sites, expiry, audience or issuer.

    issuer = FakeIssuer()
    app = create_app(token_verifier=issuer.verifier())
    headers = bearer(mint_token(roles=["engineer"], site_ids=[1001]))
"""

import json
import time
from collections.abc import Callable, Sequence
from functools import cache

import jwt
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from jwt.algorithms import ECAlgorithm, RSAAlgorithm

from constants.auth import (
    AUTH_DISCOVERY_PATH,
    AUTH_ROLE_SUPER_ADMIN,
    AUTH_SITE_ACCESS_ALL,
    AUTH_SITE_ACCESS_GRANTED,
)
from schemas.tests_models import MintedTokenClaims, TestDiscoveryDocument
from services.auth.token_verifier import JwksTokenVerifier

TEST_ISSUER = "http://issuer.test/api"
TEST_AUDIENCE = "backend-ot"
TEST_KEY_ID = "test-key-1"
TEST_JWKS_URI = f"{TEST_ISSUER}/.well-known/jwks.json"
TEST_JWKS_CACHE_SECONDS = 3600

SigningKey = rsa.RSAPrivateKey | ec.EllipticCurvePrivateKey


@cache
def rsa_test_key(name: str = "default") -> rsa.RSAPrivateKey:
    """An RSA key per name, generated once per test run."""
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@cache
def ec_test_key(name: str = "default") -> ec.EllipticCurvePrivateKey:
    return ec.generate_private_key(ec.SECP256R1())


def public_jwk(key: SigningKey, key_id: str) -> dict[str, str]:
    """The key's public half as a JWK (with kid, alg and use)."""
    if isinstance(key, rsa.RSAPrivateKey):
        jwk: dict[str, str] = json.loads(RSAAlgorithm.to_jwk(key.public_key()))
        algorithm = "RS256"
    else:
        jwk = json.loads(ECAlgorithm.to_jwk(key.public_key()))
        algorithm = "ES256"
    return jwk | {"kid": key_id, "alg": algorithm, "use": "sig"}


class FakeIssuer:
    """Serves a discovery document and a JWKS from memory, counting the fetches."""

    def __init__(self, keys: dict[str, SigningKey] | None = None, issuer: str = TEST_ISSUER) -> None:
        self.issuer = issuer
        # The `issuer` its discovery document states (a mismatch must not be trusted).
        self.advertised_issuer = issuer
        self.keys: dict[str, SigningKey] = keys if keys is not None else {TEST_KEY_ID: rsa_test_key()}
        self.discovery_fetches = 0
        self.jwks_fetches = 0
        self.failing = False

    async def fetch(self, url: str) -> bytes:
        if self.failing:
            raise OSError("connection refused")
        if url == self.issuer.rstrip("/") + AUTH_DISCOVERY_PATH:
            self.discovery_fetches += 1
            document = TestDiscoveryDocument(issuer=self.advertised_issuer, jwks_uri=TEST_JWKS_URI)
            return document.model_dump_json().encode()
        if url == TEST_JWKS_URI:
            self.jwks_fetches += 1
            key_set = {"keys": [public_jwk(key, key_id) for key_id, key in self.keys.items()]}
            return json.dumps(key_set).encode()
        raise OSError(f"404 {url}")

    def verifier(self, clock: Callable[[], float] = time.monotonic) -> JwksTokenVerifier:
        return JwksTokenVerifier(
            self.issuer, TEST_AUDIENCE, TEST_JWKS_CACHE_SECONDS, fetch=self.fetch, clock=clock
        )


def mint_token(
    *,
    roles: Sequence[str] = (AUTH_ROLE_SUPER_ADMIN,),
    site_ids: Sequence[int] = (),
    site_access: str | None = None,
    subject: str = "user-1",
    audience: str | Sequence[str] = TEST_AUDIENCE,
    issuer: str = TEST_ISSUER,
    expires_in: int = 300,
    issued_ago: int = 0,
    key: SigningKey | None = None,
    key_id: str | None = TEST_KEY_ID,
    algorithm: str = "RS256",
    claims: MintedTokenClaims | None = None,
) -> str:
    """A signed token. site_access defaults to "granted" when site_ids are given, else "all".
    `claims` replaces the built claims entirely (to leave some out)."""
    now = int(time.time()) - issued_ago
    if claims is None:
        claims = MintedTokenClaims(
            iss=issuer,
            sub=subject,
            aud=[audience] if isinstance(audience, str) else list(audience),
            iat=now,
            nbf=now,
            exp=now + expires_in,
            roles=list(roles),
            site_access=site_access
            or (AUTH_SITE_ACCESS_GRANTED if site_ids else AUTH_SITE_ACCESS_ALL),
            site_ids=list(site_ids),
        )
    headers = {"kid": key_id} if key_id is not None else {}
    signing_key = key if key is not None else rsa_test_key()
    return jwt.encode(
        claims.model_dump(exclude_none=True), signing_key, algorithm=algorithm, headers=headers
    )


def bearer(token: str) -> dict[str, str]:
    """The Authorization header for a token."""
    return {"Authorization": f"Bearer {token}"}


def role_headers(role: str, site_ids: Sequence[int] = ()) -> dict[str, str]:
    """Headers of a caller with one role, granted these sites (none = every site)."""
    return bearer(mint_token(roles=[role], site_ids=site_ids))
