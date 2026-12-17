"""Login and password constants (auth/)."""

from datetime import timedelta

# --- Passwords -------------------------------------------------------------------------------
# Shortest password accepted when one is set (create, reset, change). Existing passwords keep
# working until they are next changed.
AUTH_PASSWORD_MIN_LENGTH = 12
# Fewest different characters in a password ("aaaaaaaaaaaa", "abababababab" are refused).
AUTH_PASSWORD_MIN_DISTINCT_CHARACTERS = 5
# Refused whatever their length (compared lower-case): widely used passwords and obvious
# product-name passwords. A short local list, no network call.
AUTH_PASSWORD_COMMON = frozenset(
    {
        "123456789012",
        "1234567890123",
        "12345678901234",
        "qwertyuiop12",
        "qwertyuiop123",
        "qwerty123456",
        "1q2w3e4r5t6y",
        "1qaz2wsx3edc",
        "zaq12wsxcde3",
        "password1234",
        "password12345",
        "password123!",
        "passwordpassword",
        "p@ssw0rd1234",
        "iloveyou1234",
        "letmein12345",
        "welcome12345",
        "welcome123!",
        "changeme1234",
        "administrator",
        "adminadmin123",
        "admin1234567",
        "trustno1trustno1",
        "plusdas12345",
        "plusdas123456",
        "plusdaspassword",
        "plusdas-password",
    }
)

# --- Login attempt limits (auth/service.py, services/postgres/login_limiter.py) ------------
# Every attempt counts (a success clears the account's count). Over either limit within the
# window, login answers 429 with Retry-After, before the password is even checked.
AUTH_LOGIN_WINDOW = timedelta(minutes=15)
# Attempts per account (the email typed, known or not, so the limit reveals no accounts).
AUTH_LOGIN_MAX_ATTEMPTS_PER_ACCOUNT = 5
# Attempts per client IP, across accounts (password spraying from one address).
AUTH_LOGIN_MAX_ATTEMPTS_PER_IP = 30
# The client's address as nginx (web-plusdas) sets it; nginx overwrites any value a client sends.
# Without it (the service reached directly, local only) the TCP peer's address is used.
AUTH_CLIENT_IP_HEADER = "X-Real-IP"

# --- Access tokens (services/identity/; the JWT nginx forwards to backend-ot) -------------------
# Short-lived: a token can't be revoked, so a logout or a disabled account takes effect within
# this long at worst (the session itself ends at once).
AUTH_TOKEN_TTL = timedelta(minutes=5)
# Keycloak's default. Verifiers allow-list it (never "none" or an HMAC algorithm).
AUTH_TOKEN_ALGORITHM = "RS256"
AUTH_TOKEN_KEY_BITS = 2048
# Who the tokens are for: the services that verify them (their AUTH_AUDIENCE).
AUTH_TOKEN_AUDIENCES = ("backend-ot",)
# The browser app's client id (the `azp` claim; Keycloak's client of the same name after a switch).
AUTH_WEB_CLIENT_ID = "plusdas-web"
# This service's own identity for calls without a user (forecast jobs, the AI's reads): read-only.
AUTH_SERVICE_SUBJECT = "service-account-intelli-gateway"
AUTH_SERVICE_ROLE = "service"
AUTH_SERVICE_CLIENT_ID = "intelli-gateway"
# A service token is re-minted this long before it expires.
AUTH_SERVICE_TOKEN_REFRESH_MARGIN = timedelta(minutes=1)
# Headers of GET /v1/auth/introspect, read by nginx (auth_request_set) and forwarded on.
AUTH_TOKEN_RESPONSE_HEADER = "X-Auth-Token"
AUTH_ROLE_RESPONSE_HEADER = "X-Auth-Role"

# --- Second factor (TOTP, RFC 6238; auth/totp.py) ----------------------------------------------
# What authenticator apps use by default: SHA-1, 6 digits, a new code every 30 s.
AUTH_TOTP_DIGITS = 6
AUTH_TOTP_PERIOD_SECONDS = 30
# Codes one step before or after now are accepted too (clock drift between phone and server).
AUTH_TOTP_ALLOWED_DRIFT_STEPS = 1
# 160-bit secrets (RFC 4226's recommendation).
AUTH_TOTP_SECRET_BYTES = 20
# The account name authenticator apps show: "PlusDAS (<email>)".
AUTH_TOTP_ISSUER = "PlusDAS"

# --- Sessions ------------------------------------------------------------------------------------
# A session ends after this long without use (each use, written at most once a minute, pushes
# the end this far ahead) and, used or not, this long after login.
AUTH_SESSION_IDLE_TIMEOUT = timedelta(hours=8)
AUTH_SESSION_MAX_LIFETIME = timedelta(days=7)
# The browser string kept with a session (for the "active sessions" list) is cut to this length.
AUTH_SESSION_USER_AGENT_MAX_LENGTH = 300

# --- cross-site request check (CSRF) ----------------------------------------------------------
# Methods that change something: a browser request for one of these must come from our own pages.
AUTH_UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
# Sec-Fetch-Site values a browser sends for requests our own pages (or the user) started.
AUTH_ALLOWED_FETCH_SITES = frozenset({"same-origin", "none"})
AUTH_CROSS_SITE_MESSAGE = "cross-site requests are not allowed"
