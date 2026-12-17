"""Who is calling: the verified bearer token's principal, and the OIDC documents used to verify it."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from constants.auth import (
    AUTH_ALL_SITES_ROLES,
    AUTH_ROLE_PERMISSIONS,
    AUTH_SITE_ACCESS_ALL,
)


class TokenClaims(BaseModel):
    """The claims of a verified token that backend-ot uses (others are ignored). Missing role or
    site claims grant nothing."""

    model_config = ConfigDict(extra="ignore")

    sub: str = Field(..., min_length=1)
    roles: list[str] = Field(default_factory=list)
    site_access: Literal["all", "granted"] = "granted"
    site_ids: list[int] = Field(default_factory=list)


class Principal(BaseModel):
    """The authenticated caller: a user or a service account."""

    model_config = ConfigDict(frozen=True)

    subject: str
    roles: frozenset[str]
    site_access: Literal["all", "granted"]
    site_ids: frozenset[int]

    @classmethod
    def from_claims(cls, claims: TokenClaims) -> "Principal":
        return cls(
            subject=claims.sub,
            roles=frozenset(claims.roles),
            site_access=claims.site_access,
            site_ids=frozenset(claims.site_ids),
        )

    @property
    def sees_all_sites(self) -> bool:
        """Every site: super_admin, the service account, or site_access "all"."""
        return self.site_access == AUTH_SITE_ACCESS_ALL or not self.roles.isdisjoint(AUTH_ALL_SITES_ROLES)

    def can_access_site(self, site_id: int) -> bool:
        return self.sees_all_sites or site_id in self.site_ids

    def has_permission(self, permission: str) -> bool:
        return any(permission in AUTH_ROLE_PERMISSIONS.get(role, frozenset()) for role in self.roles)


class OidcDiscovery(BaseModel):
    """The fields of an OIDC discovery document backend-ot reads."""

    model_config = ConfigDict(extra="ignore")

    issuer: str
    jwks_uri: str


class JsonWebKeySet(BaseModel):
    """A JWK Set: each key stays a raw JWK mapping (PyJWT parses it)."""

    model_config = ConfigDict(extra="ignore")

    keys: list[dict[str, str | list[str]]]
