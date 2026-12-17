"""JwksTokenVerifier: standard OIDC/JWKS bearer token verification.

Invariants guarded: only RS256/ES256 tokens signed by a key of the configured issuer's JWKS, for
this audience, from this issuer, inside exp/nbf (30 s leeway) and carrying sub/exp/iat are
accepted; anything else (garbage, alg none, HS256 keyed with the public key, unknown kid, wrong
key type) is a 401. An unknown kid refetches the JWKS at most once per 30 s; an unreachable issuer
with no cached keys is a 503, never a pass; cached keys keep working while it is down.
"""

import base64
import hashlib
import hmac
import json
import time

import pytest
from cryptography.hazmat.primitives import serialization

from constants.auth import AUTH_ROLE_ENGINEER, AUTH_ROLE_SERVICE
from schemas.tests_models import MintedTokenClaims
from unit.auth_tokens import (
    TEST_AUDIENCE,
    TEST_ISSUER,
    TEST_KEY_ID,
    FakeIssuer,
    ec_test_key,
    mint_token,
    rsa_test_key,
)
from utils.exceptions import AuthenticationError, ServiceUnavailableError


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unsigned_parts(algorithm: str) -> str:
    valid = mint_token()
    payload = valid.split(".")[1]
    header = _b64(json.dumps({"alg": algorithm, "typ": "JWT", "kid": TEST_KEY_ID}).encode())
    return f"{header}.{payload}"


class TestAcceptedTokens:
    async def test_a_valid_token_gives_its_principal(self):
        verifier = FakeIssuer().verifier()
        token = mint_token(roles=[AUTH_ROLE_ENGINEER], site_ids=[1001, 1002], subject="42")
        principal = await verifier.verify(token)
        assert principal.subject == "42"
        assert principal.roles == frozenset({AUTH_ROLE_ENGINEER})
        assert principal.site_access == "granted"
        assert principal.site_ids == frozenset({1001, 1002})

    async def test_es256_is_accepted(self):
        issuer = FakeIssuer(keys={"ec-key": ec_test_key()})
        token = mint_token(key=ec_test_key(), key_id="ec-key", algorithm="ES256")
        assert (await issuer.verifier().verify(token)).subject == "user-1"

    async def test_expiry_within_the_leeway_is_accepted(self):
        token = mint_token(issued_ago=320, expires_in=300)  # expired 20 s ago
        assert (await FakeIssuer().verifier().verify(token)).subject == "user-1"

    async def test_missing_role_and_site_claims_grant_nothing(self):
        now = int(time.time())
        claims = MintedTokenClaims(
            iss=TEST_ISSUER, sub=AUTH_ROLE_SERVICE, aud=[TEST_AUDIENCE], iat=now, exp=now + 300
        )
        principal = await FakeIssuer().verifier().verify(mint_token(claims=claims))
        assert principal.roles == frozenset()
        assert principal.site_access == "granted" and principal.site_ids == frozenset()


class TestRejectedTokens:
    @pytest.mark.parametrize(
        "token",
        ["", "garbage", "a.b.c", "Bearer x.y.z"],
    )
    async def test_garbage_is_401(self, token):
        with pytest.raises(AuthenticationError):
            await FakeIssuer().verifier().verify(token)

    async def test_wrong_audience_is_401(self):
        with pytest.raises(AuthenticationError):
            await FakeIssuer().verifier().verify(mint_token(audience=["intelli-gateway"]))

    async def test_wrong_issuer_is_401(self):
        with pytest.raises(AuthenticationError):
            await FakeIssuer().verifier().verify(mint_token(issuer="http://evil.test/api"))

    async def test_expired_beyond_the_leeway_is_401(self):
        with pytest.raises(AuthenticationError):
            await FakeIssuer().verifier().verify(mint_token(issued_ago=400, expires_in=300))

    async def test_not_yet_valid_is_401(self):
        with pytest.raises(AuthenticationError):
            await FakeIssuer().verifier().verify(mint_token(issued_ago=-120))

    @pytest.mark.parametrize("missing", ["sub", "exp", "iat"])
    async def test_a_required_claim_missing_is_401(self, missing):
        now = int(time.time())
        claims = MintedTokenClaims(iss=TEST_ISSUER, sub="1", aud=[TEST_AUDIENCE], iat=now, exp=now + 300)
        token = mint_token(claims=claims.model_copy(update={missing: None}))
        with pytest.raises(AuthenticationError):
            await FakeIssuer().verifier().verify(token)

    async def test_alg_none_is_401(self):
        with pytest.raises(AuthenticationError):
            await FakeIssuer().verifier().verify(_unsigned_parts("none") + ".")

    async def test_hs256_keyed_with_the_public_key_is_401(self):
        public_pem = rsa_test_key().public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        signing_input = _unsigned_parts("HS256")
        signature = hmac.new(public_pem, signing_input.encode(), hashlib.sha256).digest()
        with pytest.raises(AuthenticationError):
            await FakeIssuer().verifier().verify(f"{signing_input}.{_b64(signature)}")

    async def test_a_token_signed_by_another_key_is_401(self):
        token = mint_token(key=rsa_test_key("attacker"))
        with pytest.raises(AuthenticationError):
            await FakeIssuer().verifier().verify(token)

    async def test_no_kid_is_401(self):
        with pytest.raises(AuthenticationError):
            await FakeIssuer().verifier().verify(mint_token(key_id=None))

    async def test_an_es256_header_on_an_rsa_key_is_401(self):
        token = mint_token(key=ec_test_key(), algorithm="ES256")  # kid names the RSA key
        with pytest.raises(AuthenticationError):
            await FakeIssuer().verifier().verify(token)


class TestKeyFetching:
    async def test_discovery_then_jwks_are_fetched_once_and_cached(self):
        issuer = FakeIssuer()
        verifier = issuer.verifier()
        for _ in range(3):
            await verifier.verify(mint_token())
        assert (issuer.discovery_fetches, issuer.jwks_fetches) == (1, 1)

    async def test_an_unknown_kid_refetches_once_per_interval(self):
        issuer, clock = FakeIssuer(), FakeClock()
        verifier = issuer.verifier(clock=clock)
        await verifier.verify(mint_token())
        clock.now += 60
        unknown = mint_token(key=rsa_test_key("other"), key_id="rotated")
        with pytest.raises(AuthenticationError):
            await verifier.verify(unknown)
        assert issuer.jwks_fetches == 2
        with pytest.raises(AuthenticationError):
            await verifier.verify(unknown)
        assert issuer.jwks_fetches == 2  # within 30 s of the last fetch: no refetch

    async def test_a_rotated_key_is_picked_up(self):
        issuer, clock = FakeIssuer(), FakeClock()
        verifier = issuer.verifier(clock=clock)
        await verifier.verify(mint_token())
        issuer.keys["rotated"] = rsa_test_key("rotated")
        clock.now += 31
        principal = await verifier.verify(mint_token(key=rsa_test_key("rotated"), key_id="rotated"))
        assert principal.subject == "user-1"

    async def test_an_unreachable_issuer_without_keys_is_503(self):
        issuer = FakeIssuer()
        issuer.failing = True
        with pytest.raises(ServiceUnavailableError):
            await issuer.verifier().verify(mint_token())

    async def test_cached_keys_keep_working_while_the_issuer_is_down(self):
        issuer, clock = FakeIssuer(), FakeClock()
        verifier = issuer.verifier(clock=clock)
        await verifier.verify(mint_token())
        issuer.failing = True
        clock.now += 10_000  # cache expired: the refetch fails, the stale keys stay
        assert (await verifier.verify(mint_token())).subject == "user-1"

    async def test_recovers_after_the_issuer_comes_back(self):
        issuer, clock = FakeIssuer(), FakeClock()
        verifier = issuer.verifier(clock=clock)
        issuer.failing = True
        with pytest.raises(ServiceUnavailableError):
            await verifier.verify(mint_token())
        issuer.failing = False
        clock.now += 31
        assert (await verifier.verify(mint_token())).subject == "user-1"

    async def test_a_discovery_document_for_another_issuer_is_503(self):
        issuer = FakeIssuer()
        issuer.advertised_issuer = "http://other.test/api"
        with pytest.raises(ServiceUnavailableError):
            await issuer.verifier().verify(mint_token())
