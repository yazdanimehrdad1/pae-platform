"""Test-only models for minting bearer tokens (tests/unit/auth_tokens.py)."""

from pydantic import BaseModel, ConfigDict


class MintedTokenClaims(BaseModel):
    """The claims of a test token. None = the claim is left out (to test missing claims)."""

    model_config = ConfigDict(extra="allow")

    iss: str | None = None
    sub: str | None = None
    aud: list[str] | str | None = None
    exp: int | None = None
    iat: int | None = None
    nbf: int | None = None
    roles: list[str] | None = None
    site_access: str | None = None
    site_ids: list[int] | None = None


class TestDiscoveryDocument(BaseModel):
    """What the fake issuer serves at <issuer>/.well-known/openid-configuration."""

    __test__ = False  # not a pytest test class

    issuer: str
    jwks_uri: str
