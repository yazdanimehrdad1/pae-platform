"""Signing keys for tests: generated once per test run (RSA key generation is slow), so every
test signs with the same keys."""

from collections.abc import Callable
from datetime import datetime
from functools import cache

from intelli_gateway.services.identity.local_provider import LocalIdentityProvider
from intelli_gateway.services.identity.signing_keys import SigningKey, generate_signing_key

TEST_ISSUER = "http://intelli-gateway.test/api"


@cache
def fixed_signing_key(slot: int = 0) -> SigningKey:
    del slot  # each slot is its own cached key
    return generate_signing_key()


def fixed_identity(clock: Callable[[], datetime]) -> LocalIdentityProvider:
    return LocalIdentityProvider(TEST_ISSUER, fixed_signing_key(), clock)
