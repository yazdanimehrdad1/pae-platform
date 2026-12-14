"""
Edge collector tokens: random, recognisable by prefix, stored only as a SHA-256 hash.

Invariants guarded: the stored hash matches the token and never equals it; two tokens differ; the
prefix shown in the UI is the start of the token and doesn't reveal it.
"""

import hashlib

from constants.edge import EDGE_TOKEN_PREFIX
from edge.tokens import hash_token, new_token


class TestNewToken:
    def test_hash_is_sha256_of_the_token(self) -> None:
        token = new_token()
        assert token.token_hash == hashlib.sha256(token.token.encode()).hexdigest()
        assert hash_token(token.token) == token.token_hash
        assert len(token.token_hash) == 64

    def test_tokens_are_unique(self) -> None:
        assert len({new_token().token for _ in range(50)}) == 50

    def test_prefix_is_the_start_and_short(self) -> None:
        token = new_token()
        assert token.token.startswith(EDGE_TOKEN_PREFIX)
        assert token.token.startswith(token.token_prefix)
        assert len(token.token_prefix) <= 16
        assert len(token.token) > len(token.token_prefix) + 32
