"""Issues the access tokens other services verify (OIDC-shaped, so Keycloak can replace it).

The local implementation (services/identity/local_provider.py) signs them itself and publishes
its keys; a Keycloak implementation would return Keycloak's tokens instead. Routes and the
backend-ot client only see this protocol.
"""

from typing import Any, Protocol

from intelli_gateway.schemas.tokens import TokenSubject


class IdentityProvider(Protocol):
    @property
    def issuer(self) -> str: ...

    def access_token(self, subject: TokenSubject) -> str:
        """A short-lived signed token for a logged-in user's session."""
        ...

    def service_token(self) -> str:
        """A short-lived read-only token for this service's own calls (no user)."""
        ...

    def jwks(self) -> dict[str, Any]:
        """The public keys verifiers use (RFC 7517 JWK Set)."""
        ...

    def discovery(self) -> dict[str, Any]:
        """The OIDC discovery document (the fields verifiers read)."""
        ...
