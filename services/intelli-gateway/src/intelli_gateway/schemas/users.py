"""User accounts and login sessions (intelli-gateway owns PlusDAS users).

A session is a random opaque token in an HttpOnly cookie; only its SHA-256 is stored. Passwords
are scrypt hashes (auth/passwords.py). Times are timezone-aware UTC.
"""

from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

# super_admin: every site, and the only role that manages accounts, roles, site grants and sites.
# site_admin: configures its granted sites (devices, links, AI profiles, knowledge).
# engineer: works on its granted sites (reads, dashboards, reports, alarms, live data).
Role = Literal["super_admin", "site_admin", "engineer"]
ROLES: tuple[Role, ...] = ("super_admin", "site_admin", "engineer")
# Roles that must sign in with a second factor (TOTP).
MFA_REQUIRED_ROLES: frozenset[Role] = frozenset({"super_admin", "site_admin"})

# The sign-in name is the email address, stored lower-case. A practical check, not RFC 5322:
# something@domain.tld, no spaces. Nothing is ever sent to it (yet).
EMAIL_PATTERN = r"^[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}$"
EMAIL_MAX_LENGTH = 254

# Built-in accounts: these defaults are used locally; the cloud sets its own (deploy/cloud/config).
# `.local` is a reserved, non-routable domain: these are not mailboxes.
# The first admin of a fresh install (BOOTSTRAP_ADMIN_PASSWORD; the address is configurable).
BOOTSTRAP_ADMIN_EMAIL = "admin@plusdas.local"
# The shared demo account (DEMO_USER_PASSWORD; the address is DEMO_USER_EMAIL): many people use
# it, so nobody can change its password from inside it.
DEMO_EMAIL = "demo@plusdas.local"


class User(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: int
    email: str
    display_name: str
    role: Role
    disabled: bool
    created_at: AwareDatetime
    last_login_at: AwareDatetime | None = None
    # Which sites the account works on: every site (all_sites, and always for super_admin) or
    # only site_ids (granted by a super admin).
    all_sites: bool = False
    site_ids: tuple[int, ...] = ()
    # A second factor (TOTP) is set up: login asks for its code.
    mfa_enabled: bool = False

    def sees_all_sites(self) -> bool:
        return self.role == "super_admin" or self.all_sites

    def can_access_site(self, site_id: int) -> bool:
        return self.sees_all_sites() or site_id in self.site_ids

    def must_enroll_mfa(self) -> bool:
        """Its role needs a second factor that isn't set up yet: until it is, the session can
        only set it up (or log out)."""
        return self.role in MFA_REQUIRED_ROLES and not self.mfa_enabled


class StoredUser(User):
    """A user with its secrets: only the auth service and the stores see this."""

    password_hash: str
    # The TOTP secret (base32) once set up; the pending one while being set up.
    totp_secret: str | None = None
    totp_pending_secret: str | None = None
    # The last accepted TOTP time step: a code is never accepted twice.
    totp_last_step: int | None = None


class NewUser(BaseModel):
    model_config = ConfigDict(frozen=True)

    email: str = Field(pattern=EMAIL_PATTERN, max_length=EMAIL_MAX_LENGTH)
    display_name: str = Field(min_length=1, max_length=200)
    role: Role
    password_hash: str
    all_sites: bool = False
    site_ids: tuple[int, ...] = ()


class UserSession(BaseModel):
    model_config = ConfigDict(frozen=True)

    token_hash: str
    user_id: int
    created_at: AwareDatetime
    expires_at: AwareDatetime
    last_seen_at: AwareDatetime
    # Where it was opened from (the "active sessions" list): the browser and the client address.
    user_agent: str = ""
    client_ip: str = ""


# What the auth event log records (accounts, logins, second factor). Never passwords or codes.
AuthAction = Literal[
    "login",
    "login_failed",
    "login_refused",
    "logout",
    "user_created",
    "user_updated",
    "user_disabled",
    "user_enabled",
    "password_reset",
    "password_changed",
    "site_access_changed",
    "mfa_enabled",
    "mfa_disabled",
    "mfa_reset",
    "sessions_ended",
]


class AuthEvent(BaseModel):
    model_config = ConfigDict(frozen=True)

    occurred_at: AwareDatetime
    action: AuthAction
    # Who did it (None: nobody logged in, e.g. a failed login) and to whom.
    actor_user_id: int | None = None
    target_user_id: int | None = None
    # The actor's role when it happened (None: no actor, or recorded before roles were kept).
    actor_role: Role | None = None
    # Short facts (a new role, the sites granted), never secrets nor the email typed at a
    # failed login (sometimes a password typed in the wrong box).
    detail: str = ""
    client_ip: str = ""


class StoredAuthEvent(AuthEvent):
    id: int
