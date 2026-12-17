# Identity: how sign-in and access tokens work, and how to switch to Keycloak

## Today: intelli-gateway is the identity provider

1. **Login.** The browser posts email, password and (for accounts with two-factor sign-in) a
   6-digit code to `/api/v1/auth/login`. The gateway checks them (`auth/service.py`) and creates a
   session. The browser gets only an HttpOnly cookie, `plusdas_session`, holding a random token.
   The database keeps only that token's SHA-256.
2. **Each `/api` request.** nginx (web-plusdas) sends the cookie to `GET /api/v1/auth/introspect`.
   The answer is one of:
   - 200 with `X-Auth-Token`: a 5-minute RS256 JWT, cached by nginx for 10 s;
   - 401: no valid session;
   - 403: an admin who hasn't set up two-factor sign-in yet.

   nginx forwards the request to backend-ot with `Authorization: Bearer <token>`. It replaces
   anything the client sent in that header, and the browser never sees the token.
3. **backend-ot** verifies the token with the key published at
   `<AUTH_ISSUER>/.well-known/jwks.json`, found through `<AUTH_ISSUER>/.well-known/openid-configuration`.
   It checks the signature, issuer, audience (`backend-ot`) and expiry, then applies its own
   role-to-permission map and the site claims. It never calls the gateway per request.
4. **The gateway's own calls to backend-ot** (forecast jobs, the AI's tools) carry a read-only
   service token: `sub=service-account-intelli-gateway`, `roles=["service"]`.

**Token claims.** `iss`, `sub` (the user id), `aud=["backend-ot"]`, `azp` (`plusdas-web` or
`intelli-gateway`), `exp`, `iat`, `nbf`, `jti`, `sid` (the session's public id), and:
- `roles`: one of `super_admin`, `site_admin`, `engineer`, or `service`;
- `site_access`: `all` or `granted`;
- `site_ids`: the granted sites.

**Code shape.** Routes reach the issuer only through `interfaces/identity_provider.py`
(`IdentityProvider`). The local implementation is `services/identity/local_provider.py`, and the
keys are in `services/identity/signing_keys.py`.

## Signing keys

- **The key.** `JWT_SIGNING_KEY`: a base64 PKCS#8 PEM RSA key, at least 2048 bits.
  - In the clouds it comes from Secret Manager (`intelli-gateway-jwt-signing-key`).
    `deploy/infra/gcp/bootstrap.sh` generates it, and `deploy.sh` writes it to the env file.
  - Locally, when unset, the gateway generates a key once into `LOCAL_JWT_KEY_FILE` (mode 0600).
  - Outside local, a missing key stops the service from starting.
- **The `kid`** is the key's RFC 7638 thumbprint.

**Rotation (no downtime):**
1. Copy the current key into `intelli-gateway-jwt-previous-signing-key`. It is still published,
   so tokens it signed keep verifying.
2. Put a new key into `intelli-gateway-jwt-signing-key`:
   `openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 | base64 | tr -d '\n'`, piped
   straight into `gcloud secrets versions add`. Never print it.
3. Deploy. backend-ot fetches the JWKS again when it sees the new `kid`.
4. After about 10 minutes (a token's 5 minutes plus caching), empty the previous-key secret and
   deploy again.

## What we deliberately don't build here

These are the reasons to switch to Keycloak rather than grow this service:
- OAuth for third parties or the phone app: Authorization Code + PKCE, refresh tokens.
- SSO with client companies: SAML, Entra ID.
- Passkeys (WebAuthn).

## Switching to Keycloak (A1 → A2)

1. **Run Keycloak.** Add Keycloak and its Postgres to `deploy/cloud/compose.yaml`. Keep a realm
   `plusdas` as exported JSON in `deploy/cloud/`, with:
   - realm roles `super_admin`, `site_admin`, `engineer`;
   - a group `site:<id>` per site;
   - protocol mappers that emit `roles` (a flat list), `site_access` and `site_ids`, and audience
     `backend-ot` on the client `plusdas-web`;
   - a client `intelli-gateway` (client credentials) for the service token.
2. **Move users and grants.** Export users and grants from this service (`users`,
   `user_site_grants`) into Keycloak with a one-off script.
   - Passwords are scrypt, which Keycloak can't import. Users set a new password at their first
     Keycloak login (admin-triggered reset).
   - TOTP secrets can be moved (Keycloak stores TOTP credentials), or users enroll again.
3. **Add the Keycloak provider in the gateway.** Write `services/identity/keycloak_provider.py`
   implementing `IdentityProvider`, and select it with `IDENTITY_PROVIDER=keycloak`.
   - Login becomes a redirect to Keycloak and back to `/api/v1/auth/oidc/callback`.
   - The gateway keeps the user's Keycloak tokens server-side, against the same session cookie.
   - `/introspect` returns Keycloak's access token, refreshing it when needed.
   - Users are linked by `users.external_subject` = Keycloak `sub` (`users.idp='keycloak'`),
     so their saved data keeps its `user_id`.
   - The SPA's login page gets a "Sign in" button.
4. **Point backend-ot at Keycloak.** Set `AUTH_ISSUER=https://<host>/auth/realms/plusdas`.
   Nothing else changes in backend-ot. nginx and the rest of the SPA don't change either.
5. **Check it.** `make e2e-auth` must still pass. Back-channel logout from Keycloak should end the
   gateway session by `sid`.
