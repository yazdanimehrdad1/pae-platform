"""Authentication (OIDC/JWKS bearer tokens) and authorization (roles -> permissions)."""

# --- verifying tokens ---

# Signature algorithms a token may use. Asymmetric only: never "none" or HS* (a public key must
# never be usable as an HMAC secret).
AUTH_ALLOWED_ALGORITHMS = ("RS256", "ES256")
# Claims every token must carry (iss and aud are checked against the settings on top).
AUTH_REQUIRED_CLAIMS = ("sub", "exp", "iat")
# Clock skew tolerated on exp / nbf / iat, in seconds.
AUTH_CLOCK_LEEWAY_SECONDS = 30
# An unknown key id refetches the JWKS at most this often, so bad tokens can't hammer the issuer.
AUTH_JWKS_REFETCH_MIN_INTERVAL_SECONDS = 30.0
# Timeout of one HTTP fetch of the discovery document or the JWKS, in seconds.
AUTH_HTTP_TIMEOUT_SECONDS = 5.0
# Where an OIDC issuer publishes its discovery document (appended to the issuer).
AUTH_DISCOVERY_PATH = "/.well-known/openid-configuration"
# The largest discovery / JWKS document read, in bytes.
AUTH_HTTP_MAX_RESPONSE_BYTES = 1_000_000

# --- public error texts ---

# 401 body: the bearer token is missing.
AUTH_MISSING_TOKEN_MESSAGE = "Authentication required (Authorization: Bearer <token>)"
# 401 body: the token failed verification (the reason is only logged).
AUTH_INVALID_TOKEN_MESSAGE = "Invalid or expired token"
# 503 body: the issuer's keys could not be fetched.
AUTH_KEYS_UNAVAILABLE_MESSAGE = "Authentication is temporarily unavailable; try again shortly"
# 403 body: the principal's roles lack the permission.
AUTH_FORBIDDEN_PERMISSION_MESSAGE = "You do not have permission to do this"
# 403 body: the principal has no access to the site.
AUTH_FORBIDDEN_SITE_MESSAGE = "You do not have access to this site"

# --- roles and site access (claims `roles`, `site_access`, `site_ids`) ---

AUTH_ROLE_SUPER_ADMIN = "super_admin"
AUTH_ROLE_SITE_ADMIN = "site_admin"
AUTH_ROLE_ENGINEER = "engineer"
# The identity provider's own read-only account (e.g. intelli-gateway's AI tools).
AUTH_ROLE_SERVICE = "service"
# Roles that see every site whatever site_access says.
AUTH_ALL_SITES_ROLES = frozenset({AUTH_ROLE_SUPER_ADMIN, AUTH_ROLE_SERVICE})
# site_access value: every site.
AUTH_SITE_ACCESS_ALL = "all"
# site_access value: only the sites in site_ids.
AUTH_SITE_ACCESS_GRANTED = "granted"

# --- permissions ---

# Any GET/HEAD.
AUTH_PERMISSION_READ = "read"
# Historian/CSV exports (POST routes that only read).
AUTH_PERMISSION_EXPORT = "export"
# Start/stop/resume/delete live register streams and read their snapshots.
AUTH_PERMISSION_LIVE_STREAM = "live_stream"
# Create/change/delete site dashboards.
AUTH_PERMISSION_EDIT_DASHBOARDS = "edit_dashboards"
# Report templates, runs and schedules.
AUTH_PERMISSION_EDIT_REPORTS = "edit_reports"
# Alarm definitions.
AUTH_PERMISSION_EDIT_ALARMS = "edit_alarms"
# A site's configuration: the site, SLD, devices, points, cloud link, edge mux pairing.
AUTH_PERMISSION_CONFIGURE_SITE = "configure_site"
# Create, delete and restore sites.
AUTH_PERMISSION_MANAGE_SITES = "manage_sites"
# Read the audit log (of the sites the principal can access).
AUTH_PERMISSION_VIEW_AUDIT = "view_audit"

# What an engineer may do.
AUTH_ENGINEER_PERMISSIONS = frozenset(
    {
        AUTH_PERMISSION_READ,
        AUTH_PERMISSION_EXPORT,
        AUTH_PERMISSION_LIVE_STREAM,
        AUTH_PERMISSION_EDIT_DASHBOARDS,
        AUTH_PERMISSION_EDIT_REPORTS,
        AUTH_PERMISSION_EDIT_ALARMS,
    }
)
# What a site admin may do: an engineer's, plus configuring sites and reading their audit log.
AUTH_SITE_ADMIN_PERMISSIONS = AUTH_ENGINEER_PERMISSIONS | {
    AUTH_PERMISSION_CONFIGURE_SITE,
    AUTH_PERMISSION_VIEW_AUDIT,
}
# Each role's permissions; a principal has the union over its roles (unknown roles: none).
AUTH_ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    AUTH_ROLE_SUPER_ADMIN: AUTH_SITE_ADMIN_PERMISSIONS | {AUTH_PERMISSION_MANAGE_SITES},
    AUTH_ROLE_SITE_ADMIN: AUTH_SITE_ADMIN_PERMISSIONS,
    AUTH_ROLE_ENGINEER: AUTH_ENGINEER_PERMISSIONS,
    AUTH_ROLE_SERVICE: frozenset({AUTH_PERMISSION_READ}),
}

# HTTP methods that only read: they need AUTH_PERMISSION_READ (unless a route says otherwise).
AUTH_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
# The OpenAPI security scheme name of the bearer token.
AUTH_OPENAPI_SCHEME_NAME = "bearerAuth"
