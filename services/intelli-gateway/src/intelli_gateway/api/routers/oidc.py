"""The token issuer's public documents (OIDC discovery and the JWK Set), as Keycloak serves them:
verifiers (backend-ot) read the keys here. Public keys only; no login needed."""

from typing import Any

from fastapi import APIRouter, Depends, Response

from intelli_gateway.api.dependencies import get_identity
from intelli_gateway.interfaces.identity_provider import IdentityProvider
from intelli_gateway.services.identity.local_provider import DISCOVERY_PATH, JWKS_PATH

router = APIRouter(tags=["oidc"])
# Verifiers cache the keys; a short cache keeps a rotation visible within minutes.
PUBLIC_DOCUMENT_CACHE = "public, max-age=300"


@router.get(DISCOVERY_PATH, summary="OIDC discovery: the issuer and where its keys are")
async def discovery(
    response: Response, identity: IdentityProvider = Depends(get_identity)
) -> dict[str, Any]:
    response.headers["Cache-Control"] = PUBLIC_DOCUMENT_CACHE
    return identity.discovery()


@router.get(JWKS_PATH, summary="The public keys access tokens are signed with (JWK Set)")
async def jwks(
    response: Response, identity: IdentityProvider = Depends(get_identity)
) -> dict[str, Any]:
    response.headers["Cache-Control"] = PUBLIC_DOCUMENT_CACHE
    return identity.jwks()
