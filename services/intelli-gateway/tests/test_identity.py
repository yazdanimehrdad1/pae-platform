"""The token issuer: what it signs, what it publishes and how keys rotate.

Invariant guarded: an access token verifies only with the published key set, for the configured
issuer and audience, and only within its 5 minutes; it carries the user's id, roles, site access
and session; a token signed with an earlier key still verifies while that key is published as
the previous one; a key's id is stable; JWT_SIGNING_KEY is required outside local, and locally
one generated key is shared through its file.
"""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import jwt
import pytest
from doubles.fakes import FIXED_NOW, make_settings
from doubles.identity import TEST_ISSUER, fixed_signing_key
from jwt.utils import base64url_decode, base64url_encode

from intelli_gateway.constants.auth import AUTH_SERVICE_ROLE, AUTH_SERVICE_SUBJECT, AUTH_TOKEN_TTL
from intelli_gateway.schemas.tokens import TokenSubject
from intelli_gateway.services.identity.local_provider import LocalIdentityProvider
from intelli_gateway.services.identity.signing_keys import (
    encode_signing_key,
    load_signing_key,
    local_signing_key,
)
from intelli_gateway.utils.exceptions import ConfigurationError
from intelli_gateway.wiring import build_identity

SUBJECT = TokenSubject(
    user_id=7, roles=("engineer",), site_access="granted", site_ids=(3, 5), session_id="abc123"
)


class Clock:
    def __init__(self) -> None:
        self.now = FIXED_NOW

    def __call__(self) -> datetime:
        return self.now


def verify(published: LocalIdentityProvider, token: str, at: datetime) -> dict[str, Any]:
    """Verifies the way backend-ot does: the key by kid from the published set, RS256 only,
    issuer and audience checked; the lifetime against the test clock (PyJWT uses the real one)."""
    keys = {key["kid"]: jwt.PyJWK(key) for key in published.jwks()["keys"]}
    header = jwt.get_unverified_header(token)
    if header["kid"] not in keys:
        raise jwt.InvalidKeyError("unknown kid")
    claims: dict[str, Any] = jwt.decode(
        token,
        keys[header["kid"]].key,
        algorithms=["RS256"],
        audience="backend-ot",
        issuer=TEST_ISSUER,
        options={"verify_exp": False, "verify_nbf": False, "verify_iat": False},
    )
    if not claims["nbf"] <= at.timestamp() < claims["exp"]:
        raise jwt.ExpiredSignatureError("outside the token's lifetime")
    return claims


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def provider(clock: Clock) -> LocalIdentityProvider:
    return LocalIdentityProvider(TEST_ISSUER, fixed_signing_key(), clock)


class TestAccessTokens:
    def test_a_token_carries_the_user_and_verifies_with_the_published_keys(
        self, provider: LocalIdentityProvider, clock: Clock
    ) -> None:
        token = provider.access_token(SUBJECT)
        header = jwt.get_unverified_header(token)
        assert header["alg"] == "RS256" and header["kid"] == fixed_signing_key().kid
        claims = verify(provider, token, clock.now)
        assert claims["sub"] == "7"
        assert claims["roles"] == ["engineer"]
        assert (claims["site_access"], claims["site_ids"]) == ("granted", [3, 5])
        assert (claims["sid"], claims["azp"], claims["aud"]) == (
            "abc123",
            "plusdas-web",
            ["backend-ot"],
        )
        assert claims["exp"] - claims["iat"] == AUTH_TOKEN_TTL.total_seconds()

    def test_a_token_expires_after_five_minutes(
        self, provider: LocalIdentityProvider, clock: Clock
    ) -> None:
        token = provider.access_token(SUBJECT)
        verify(provider, token, clock.now + AUTH_TOKEN_TTL - timedelta(seconds=1))
        with pytest.raises(jwt.ExpiredSignatureError):
            verify(provider, token, clock.now + AUTH_TOKEN_TTL)

    def test_another_key_or_a_changed_claim_never_verifies(
        self, provider: LocalIdentityProvider, clock: Clock
    ) -> None:
        stranger = LocalIdentityProvider(TEST_ISSUER, fixed_signing_key(1), clock)
        with pytest.raises(jwt.InvalidKeyError):
            verify(provider, stranger.access_token(SUBJECT), clock.now)
        header, payload, signature = provider.access_token(SUBJECT).split(".")
        forged = base64url_encode(
            base64url_decode(payload).replace(b'"engineer"', b'"site_admin"')
        ).decode()
        with pytest.raises(jwt.InvalidSignatureError):
            verify(provider, f"{header}.{forged}.{signature}", clock.now)

    def test_a_previous_key_stays_published_after_a_rotation(self, clock: Clock) -> None:
        before = LocalIdentityProvider(TEST_ISSUER, fixed_signing_key(1), clock)
        token = before.access_token(SUBJECT)
        after = LocalIdentityProvider(
            TEST_ISSUER, fixed_signing_key(), clock, previous_keys=[fixed_signing_key(1)]
        )
        assert [key["kid"] for key in after.jwks()["keys"]] == [
            fixed_signing_key().kid,
            fixed_signing_key(1).kid,
        ]
        assert verify(after, token, clock.now)["sub"] == "7"
        assert (
            jwt.get_unverified_header(after.access_token(SUBJECT))["kid"] == fixed_signing_key().kid
        )

    def test_the_service_token_is_read_only_and_reused_until_near_expiry(
        self, provider: LocalIdentityProvider, clock: Clock
    ) -> None:
        token = provider.service_token()
        claims = verify(provider, token, clock.now)
        assert (claims["sub"], claims["roles"]) == (AUTH_SERVICE_SUBJECT, [AUTH_SERVICE_ROLE])
        clock.now += timedelta(minutes=3)
        assert provider.service_token() == token
        clock.now += timedelta(minutes=1, seconds=1)
        assert provider.service_token() != token

    def test_discovery_points_at_the_key_set(self, provider: LocalIdentityProvider) -> None:
        document = provider.discovery()
        assert document["issuer"] == TEST_ISSUER
        assert document["jwks_uri"] == f"{TEST_ISSUER}/.well-known/jwks.json"
        assert all("d" not in key for key in provider.jwks()["keys"])  # public parts only


class TestSigningKeys:
    def test_a_key_round_trips_with_a_stable_id(self) -> None:
        key = fixed_signing_key()
        assert load_signing_key(encode_signing_key(key)).kid == key.kid

    @pytest.mark.parametrize("encoded", ["", "not base64!", "aGVsbG8="])
    def test_anything_but_a_pem_private_key_is_refused(self, encoded: str) -> None:
        with pytest.raises(ConfigurationError):
            load_signing_key(encoded)

    def test_locally_one_generated_key_is_shared_through_its_file(self, tmp_path: Path) -> None:
        path = tmp_path / "key.pem"
        first = local_signing_key(path)
        assert local_signing_key(path).kid == first.kid

    def test_the_key_is_required_outside_local(self, clock: Clock) -> None:
        settings = make_settings(ANTHROPIC_API_KEY="test-key", DEPLOY_ENV="prod")
        with pytest.raises(ConfigurationError, match="JWT_SIGNING_KEY"):
            build_identity(settings, clock)

    def test_the_configured_key_signs(self, clock: Clock) -> None:
        settings = make_settings(
            ANTHROPIC_API_KEY="test-key",
            DEPLOY_ENV="prod",
            JWT_SIGNING_KEY=encode_signing_key(fixed_signing_key()),
            AUTH_TOKEN_ISSUER=TEST_ISSUER,
        )
        identity = build_identity(settings, clock)
        assert [key["kid"] for key in identity.jwks()["keys"]] == [fixed_signing_key().kid]
