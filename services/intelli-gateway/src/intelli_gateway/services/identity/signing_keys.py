"""RSA signing keys for the access tokens: loaded from the environment (a base64 PEM, written by
the cloud deploy from Secret Manager) or, locally only, generated once into a private file.

Each key's `kid` is its RFC 7638 thumbprint, so the same key always gets the same id and a
verifier that sees an unknown kid knows to refetch the key set.
"""

import base64
import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from intelli_gateway.constants.auth import AUTH_TOKEN_ALGORITHM, AUTH_TOKEN_KEY_BITS
from intelli_gateway.utils.exceptions import ConfigurationError


@dataclass(frozen=True)
class SigningKey:
    kid: str
    private_key: rsa.RSAPrivateKey

    def public_jwk(self) -> dict[str, Any]:
        jwk: dict[str, Any] = json.loads(RSAAlgorithm.to_jwk(self.private_key.public_key()))
        return {**jwk, "kid": self.kid, "use": "sig", "alg": AUTH_TOKEN_ALGORITHM}


def generate_signing_key() -> SigningKey:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=AUTH_TOKEN_KEY_BITS)
    return SigningKey(kid=_thumbprint(private_key.public_key()), private_key=private_key)


def load_signing_key(encoded_pem: str) -> SigningKey:
    """A key from its base64-encoded PEM (one line, so it fits an env file)."""
    try:
        pem = base64.b64decode(encoded_pem.strip(), validate=True)
        private_key = serialization.load_pem_private_key(pem, password=None)
    except (ValueError, TypeError) as error:
        raise ConfigurationError(
            "a JWT signing key is not a base64-encoded PEM private key"
        ) from error
    if not isinstance(private_key, rsa.RSAPrivateKey) or private_key.key_size < 2048:
        raise ConfigurationError("a JWT signing key must be an RSA key of at least 2048 bits")
    return SigningKey(kid=_thumbprint(private_key.public_key()), private_key=private_key)


def encode_signing_key(key: SigningKey) -> str:
    """The base64 PEM load_signing_key reads (tests, and documenting the format)."""
    pem = key.private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    return base64.b64encode(pem).decode("ascii")


def _thumbprint(public_key: rsa.RSAPublicKey) -> str:
    """RFC 7638: SHA-256 of the canonical JSON of the required members, base64url."""
    jwk = json.loads(RSAAlgorithm.to_jwk(public_key))
    canonical = json.dumps(
        {"e": jwk["e"], "kty": "RSA", "n": jwk["n"]}, separators=(",", ":"), sort_keys=True
    )
    digest = hashlib.sha256(canonical.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def local_signing_key(path: Path) -> SigningKey:
    """Local only (no JWT_SIGNING_KEY): the key in `path`, created there (mode 600) the first
    time. One file, so the running service and the CLIs run beside it (`docker compose exec`,
    `make run`) sign with the same key the service publishes."""
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return load_signing_key(path.read_text(encoding="ascii"))
    key = generate_signing_key()
    with os.fdopen(descriptor, "w", encoding="ascii") as file:
        file.write(encode_signing_key(key))
    return key
