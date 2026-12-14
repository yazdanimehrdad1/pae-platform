"""Edge collector tokens: random, shown once, stored only as a SHA-256 hash.

A token has 256 random bits, so a plain SHA-256 is enough to store it (no salt or slow hash needed:
those protect guessable passwords, and a token can't be guessed).
"""

import hashlib
import secrets

from constants.edge import EDGE_TOKEN_PREFIX
from schemas.edge.internal import NewToken

_PREFIX_SHOWN = len(EDGE_TOKEN_PREFIX) + 4


def hash_token(token: str) -> str:
    """The stored form of a token: its SHA-256, hex."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def new_token() -> NewToken:
    """A fresh token, its hash, and the first characters the UI shows to recognise it."""
    token = EDGE_TOKEN_PREFIX + secrets.token_urlsafe(32)
    return NewToken(token=token, token_hash=hash_token(token), token_prefix=token[:_PREFIX_SHOWN])
