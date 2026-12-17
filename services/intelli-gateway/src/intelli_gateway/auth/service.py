"""AuthService: users, login, sessions and the second factor. The API layer only moves the token
between this service and the cookie; nothing else here knows about HTTP.

- Login checks the password (and, once set up, the TOTP code) and creates a session: a random
  token for the cookie, only its SHA-256 in the store. Before anything is checked, the attempt
  passes the login limits (per account and per client IP, constants/auth.py); over them,
  RateLimitedError (429).
- Roles: super_admin (every site; manages accounts, roles and site grants), admin and engineer
  (their granted sites, or every site with all_sites). Admins and super admins must set up a
  second factor: until they do, their session can only set it up.
- A new password must pass the policy: length, variety, not common, not the email.
- A session ends after AUTH_SESSION_IDLE_TIMEOUT without use, and AUTH_SESSION_MAX_LIFETIME after
  login whatever happens. Each use slides the idle end forward (written at most once per touch
  interval).
- Logout deletes the session; disabling a user, changing their password or role, or resetting
  their second factor deletes all of theirs; a disabled user's leftover session is refused.
- Every login, logout and account change is recorded in the auth event log (never secrets).
"""

import asyncio
import hashlib
import re
import secrets
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta

from intelli_gateway.auth import totp
from intelli_gateway.auth.passwords import DUMMY_HASH, hash_password, verify_password
from intelli_gateway.constants.audit_events import AUDIT_EVENTS_RETENTION_DAYS
from intelli_gateway.constants.auth import (
    AUTH_LOGIN_MAX_ATTEMPTS_PER_ACCOUNT,
    AUTH_LOGIN_MAX_ATTEMPTS_PER_IP,
    AUTH_LOGIN_WINDOW,
    AUTH_PASSWORD_COMMON,
    AUTH_PASSWORD_MIN_DISTINCT_CHARACTERS,
    AUTH_PASSWORD_MIN_LENGTH,
    AUTH_SESSION_IDLE_TIMEOUT,
    AUTH_SESSION_MAX_LIFETIME,
    AUTH_SESSION_USER_AGENT_MAX_LENGTH,
)
from intelli_gateway.interfaces.auth_event_log import AuthEventLog
from intelli_gateway.interfaces.login_limiter import LoginLimiter
from intelli_gateway.interfaces.user_store import UserStore
from intelli_gateway.schemas.login_limits import LoginLimits
from intelli_gateway.schemas.tokens import TokenSubject
from intelli_gateway.schemas.users import (
    DEMO_EMAIL,
    EMAIL_MAX_LENGTH,
    EMAIL_PATTERN,
    AuthAction,
    AuthEvent,
    NewUser,
    Role,
    StoredAuthEvent,
    StoredUser,
    User,
    UserSession,
)
from intelli_gateway.utils.exceptions import (
    ConflictError,
    ForbiddenError,
    InvalidRequestError,
    MfaRequiredError,
    MfaSetupRequiredError,
    NotFoundError,
    RateLimitedError,
    UnauthorizedError,
)

INVALID_LOGIN = "wrong email or password"
INVALID_CODE = "wrong or expired code"
TOO_MANY_LOGINS = "too many login attempts; try again later"
MFA_SETUP_REQUIRED = "set up two-factor sign-in first (Settings)"
DEFAULT_LOGIN_LIMITS = LoginLimits(
    window=AUTH_LOGIN_WINDOW,
    max_per_account=AUTH_LOGIN_MAX_ATTEMPTS_PER_ACCOUNT,
    max_per_ip=AUTH_LOGIN_MAX_ATTEMPTS_PER_IP,
)


@dataclass(frozen=True)
class SessionSettings:
    # A session ends after this long without use...
    idle_timeout: timedelta = AUTH_SESSION_IDLE_TIMEOUT
    # ...and this long after login, used or not.
    max_lifetime: timedelta = AUTH_SESSION_MAX_LIFETIME
    # last_seen_at / expires_at are written at most this often per session.
    touch_interval: timedelta = timedelta(minutes=1)


@dataclass(frozen=True)
class Authenticated:
    user: User
    # The session's id in access tokens (`sid`): a prefix of the token's hash, never the token.
    session_id: str = ""
    # When the session ends at the latest (login + max lifetime): the cookie's lifetime.
    ends_at: datetime | None = None
    # Set when this request slid the expiry forward: the cookie should be re-issued with it.
    renewed_until: datetime | None = None


@dataclass(frozen=True)
class TotpSetup:
    """A second factor being set up: the secret to type, or the URI to scan."""

    secret: str
    uri: str


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def session_id(token_hash: str) -> str:
    """A session's public id (the `sid` claim, the sessions list): the first half of its token's
    hash."""
    return token_hash[:32]


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _public(user: User) -> User:
    """The user without its secrets (a StoredUser narrowed to User)."""
    return User.model_validate(user.model_dump(include=set(User.model_fields)))


class AuthService:
    def __init__(
        self,
        store: UserStore,
        clock: Callable[[], datetime],
        settings: SessionSettings | None = None,
        demo_email: str = DEMO_EMAIL,
        login_limiter: LoginLimiter | None = None,
        login_limits: LoginLimits = DEFAULT_LOGIN_LIMITS,
        events: AuthEventLog | None = None,
    ) -> None:
        self._store = store
        self._clock = clock
        self._settings = settings or SessionSettings()
        # None only where nobody logs in (the manage_users CLI); the service always has one.
        self._login_limiter = login_limiter
        self._login_limits = login_limits
        # None only in the CLI and unit tests that don't look at it.
        self._events = events
        # The shared demo account: its password can't be changed from inside it.
        self._demo_email = normalize_email(demo_email)

    @property
    def session_max_lifetime(self) -> timedelta:
        return self._settings.max_lifetime

    def now(self) -> datetime:
        return self._clock()

    # --- accounts ---------------------------------------------------------------------------

    async def create_user(
        self,
        email: str,
        display_name: str,
        role: Role,
        password: str,
        *,
        all_sites: bool = False,
        site_ids: Sequence[int] = (),
        actor_id: int | None = None,
        client_ip: str = "",
    ) -> User:
        _check_email(normalize_email(email))
        _check_password(password, email)
        password_hash = await asyncio.to_thread(hash_password, password)
        user = await self._store.create_user(
            NewUser(
                email=normalize_email(email),
                display_name=display_name.strip(),
                role=role,
                password_hash=password_hash,
                all_sites=all_sites,
                site_ids=tuple(_site_ids(site_ids)),
            ),
            created_at=self._clock(),
        )
        await self._record("user_created", actor_id, user.id, f"role {role}", client_ip)
        return _public(user)

    async def set_disabled(self, email: str, disabled: bool) -> User:
        user = await self._require_user(email)
        await self._store.set_disabled(user.id, disabled)
        await self._record("user_disabled" if disabled else "user_enabled", None, user.id)
        return _public(user.model_copy(update={"disabled": disabled}))

    async def set_password(self, email: str, password: str) -> User:
        _check_password(password, email)
        user = await self._require_user(email)
        await self._store.set_password_hash(
            user.id, await asyncio.to_thread(hash_password, password)
        )
        await self._record("password_reset", None, user.id, "from the command line")
        return _public(user)

    async def list_users(self) -> list[User]:
        return [_public(user) for user in await self._store.list_users()]

    async def get_user(self, user_id: int) -> User:
        return _public(await self._require_user_id(user_id))

    async def update_user(
        self,
        actor: User,
        user_id: int,
        *,
        display_name: str | None = None,
        role: Role | None = None,
        disabled: bool | None = None,
        client_ip: str = "",
    ) -> User:
        """A super admin's change to an account. Nobody can change their own role or disable
        themselves, so there is always a super admin left. A role change or disabling ends the
        user's sessions (the next login gets the new role)."""
        user = await self._require_user_id(user_id)
        if user.id == actor.id and ((role is not None and role != user.role) or disabled):
            raise InvalidRequestError("you can't change your own role or disable your own account")
        if display_name is not None or role is not None:
            name = display_name.strip() if display_name is not None else user.display_name
            if not name:
                raise InvalidRequestError("the display name can't be empty")
            await self._store.update_user(user.id, name, role or user.role)
            if role is not None and role != user.role:
                await self._store.end_sessions(user.id)
                await self._record(
                    "user_updated", actor, user.id, f"role {user.role} -> {role}", client_ip
                )
            elif name != user.display_name:
                await self._record("user_updated", actor, user.id, "display name", client_ip)
        if disabled is not None and disabled != user.disabled:
            await self._store.set_disabled(user.id, disabled)
            action: AuthAction = "user_disabled" if disabled else "user_enabled"
            await self._record(action, actor, user.id, "", client_ip)
        return _public(await self._require_user_id(user.id))

    async def set_site_access(
        self,
        actor: User,
        user_id: int,
        *,
        all_sites: bool,
        site_ids: Sequence[int],
        client_ip: str = "",
    ) -> User:
        """A super admin sets which sites an account works on: every site, or the listed ones.
        Its access tokens carry the change from their next renewal (within minutes)."""
        user = await self._require_user_id(user_id)
        granted = _site_ids(site_ids)
        await self._store.set_site_access(user.id, all_sites, granted)
        detail = "all sites" if all_sites else f"sites {', '.join(map(str, granted)) or 'none'}"
        await self._record("site_access_changed", actor, user.id, detail, client_ip)
        return _public(await self._require_user_id(user.id))

    async def reset_password(
        self, user_id: int, password: str, *, actor_id: int | None = None, client_ip: str = ""
    ) -> None:
        """A super admin sets a user's password; every session of that user ends."""
        user = await self._require_user_id(user_id)
        _check_password(password, user.email)
        await self._store.set_password_hash(
            user.id, await asyncio.to_thread(hash_password, password)
        )
        await self._record("password_reset", actor_id, user.id, "", client_ip)

    async def change_own_password(
        self,
        user_id: int,
        token: str,
        current_password: str,
        new_password: str,
        client_ip: str = "",
    ) -> None:
        """The user's own change: needs the current password. Their other sessions end; this one
        (`token`) stays."""
        user = await self._require_user_id(user_id)
        if user.email == self._demo_email:
            raise ForbiddenError("the shared demo account's password can't be changed")
        if not await asyncio.to_thread(verify_password, current_password, user.password_hash):
            raise ForbiddenError("the current password is wrong")
        _check_password(new_password, user.email)
        await self._store.set_password_hash(
            user.id,
            await asyncio.to_thread(hash_password, new_password),
            keep_token_hash=hash_token(token),
        )
        await self._record("password_changed", user, user.id, "", client_ip)

    async def ensure_bootstrap_admin(self, email: str, password: str) -> User | None:
        """A fresh install's first super admin (from the environment's secret): created only
        while there are no users at all, so a later password change is never undone."""
        if await self._store.list_users():
            return None
        return await self.create_user(email, "Administrator", "super_admin", password)

    async def ensure_demo_user(self, email: str, password: str) -> bool:
        """Keeps the demo account in line with its secret: an engineer on every site, created if
        missing, its password reset if the secret changed (a super admin may still disable it or
        narrow its sites). True if anything changed."""
        user = await self._store.get_user_by_email(normalize_email(email))
        if user is None:
            await self.create_user(email, "Demo engineer", "engineer", password, all_sites=True)
            return True
        if await asyncio.to_thread(verify_password, password, user.password_hash):
            return False
        await self.reset_password(user.id, password)
        return True

    # --- login and sessions -------------------------------------------------------------------

    async def login(
        self,
        email: str,
        password: str,
        client_ip: str = "",
        *,
        code: str | None = None,
        user_agent: str = "",
    ) -> tuple[User, str]:
        """The user and a new session token. Raises RateLimitedError when the account or the
        client IP is over the login limits (checked first, so a locked-out guess is never
        verified); UnauthorizedError for a wrong email or password, or a disabled account (one
        message for all three); MfaRequiredError when the account has a second factor and no
        code came; UnauthorizedError(INVALID_CODE) for a wrong code."""
        now = self._clock()
        account_key = login_account_key(email)
        if self._login_limiter is not None:
            admission = await self._login_limiter.start(
                account_key, client_ip, now, self._login_limits
            )
            if not admission.allowed:
                retry_after = None
                if admission.retry_at is not None:
                    retry_after = max(1, int((admission.retry_at - now).total_seconds() + 0.999))
                await self._record("login_refused", None, None, "over the login limits", client_ip)
                raise RateLimitedError(TOO_MANY_LOGINS, retry_after_s=retry_after)
        user = await self._store.get_user_by_email(normalize_email(email))
        matches = await asyncio.to_thread(
            verify_password, password, user.password_hash if user else DUMMY_HASH
        )
        if user is None or not matches or user.disabled:
            # The typed email isn't recorded: it is sometimes a password typed in the wrong box.
            target = user.id if user is not None else None
            await self._record("login_failed", None, target, "", client_ip)
            raise UnauthorizedError(INVALID_LOGIN)
        if user.totp_secret is not None:
            if not code:
                raise MfaRequiredError("enter the 6-digit code from your authenticator app")
            step = totp.matching_step(user.totp_secret, code, now)
            if step is None or not await self._store.claim_totp_step(user.id, step):
                await self._record("login_failed", None, user.id, "wrong code", client_ip)
                raise UnauthorizedError(INVALID_CODE)
        if self._login_limiter is not None:
            await self._login_limiter.succeeded(account_key)
        token = secrets.token_urlsafe(32)
        await self._store.delete_expired_sessions(now)
        await self._store.create_session(
            UserSession(
                token_hash=hash_token(token),
                user_id=user.id,
                created_at=now,
                expires_at=min(
                    now + self._settings.idle_timeout, now + self._settings.max_lifetime
                ),
                last_seen_at=now,
                user_agent=user_agent[:AUTH_SESSION_USER_AGENT_MAX_LENGTH],
                client_ip=client_ip,
            )
        )
        await self._store.set_last_login(user.id, now)
        await self._record("login", user, user.id, "", client_ip)
        return _public(user.model_copy(update={"last_login_at": now})), token

    async def authenticate(self, token: str) -> Authenticated:
        """The session's user. Raises UnauthorizedError for an unknown, idle, too old or revoked
        session, or a disabled user."""
        token_hash = hash_token(token)
        session = await self._store.get_session(token_hash)
        now = self._clock()
        if session is None:
            raise UnauthorizedError("not logged in")
        ends_at = session.created_at + self._settings.max_lifetime
        if session.expires_at <= now or ends_at <= now:
            await self._store.delete_session(token_hash)
            raise UnauthorizedError("session expired")
        user = await self._store.get_user(session.user_id)
        if user is None or user.disabled:
            await self._store.delete_session(token_hash)
            raise UnauthorizedError("not logged in")
        renewed_until = None
        if now - session.last_seen_at >= self._settings.touch_interval:
            renewed_until = min(now + self._settings.idle_timeout, ends_at)
            await self._store.touch_session(token_hash, last_seen_at=now, expires_at=renewed_until)
        return Authenticated(
            user=_public(user),
            session_id=session_id(token_hash),
            ends_at=ends_at,
            renewed_until=renewed_until,
        )

    async def token_subject(self, authenticated: Authenticated) -> TokenSubject:
        """What an access token for this session says: the user, role and sites. Refused while
        the account still has to set up its second factor."""
        user = authenticated.user
        if user.must_enroll_mfa():
            raise MfaSetupRequiredError(MFA_SETUP_REQUIRED)
        return TokenSubject(
            user_id=user.id,
            roles=(user.role,),
            site_access="all" if user.sees_all_sites() else "granted",
            site_ids=user.site_ids if not user.sees_all_sites() else (),
            session_id=authenticated.session_id,
        )

    async def logout(self, token: str, client_ip: str = "") -> None:
        token_hash = hash_token(token)
        session = await self._store.get_session(token_hash)
        await self._store.delete_session(token_hash)
        if session is not None:
            await self._record("logout", session.user_id, session.user_id, "", client_ip)

    async def list_sessions(self, user_id: int) -> list[UserSession]:
        now = self._clock()
        return [
            session
            for session in await self._store.list_sessions(user_id)
            if session.expires_at > now and session.created_at + self._settings.max_lifetime > now
        ]

    async def end_sessions(
        self,
        user_id: int,
        *,
        keep_token: str | None = None,
        only_session_id: str | None = None,
        client_ip: str = "",
    ) -> int:
        """Logs the user out elsewhere: every session but `keep_token`, or only
        `only_session_id` (one of the user's own)."""
        if only_session_id is not None:
            sessions = await self._store.list_sessions(user_id)
            match = next((s for s in sessions if session_id(s.token_hash) == only_session_id), None)
            if match is None:
                raise NotFoundError("no such session")
            await self._store.delete_session(match.token_hash)
            ended = 1
        else:
            keep = hash_token(keep_token) if keep_token is not None else None
            ended = await self._store.end_sessions(user_id, keep_token_hash=keep)
        await self._record("sessions_ended", user_id, user_id, f"{ended} ended", client_ip)
        return ended

    # --- second factor (TOTP) ----------------------------------------------------------------

    async def start_totp(self, user_id: int) -> TotpSetup:
        """A new secret to set up in an authenticator app; confirm it with a code."""
        user = await self._require_user_id(user_id)
        if user.totp_secret is not None:
            raise ConflictError("two-factor sign-in is already set up")
        secret = totp.new_secret()
        await self._store.set_totp_pending(user.id, secret)
        return TotpSetup(secret=secret, uri=totp.provisioning_uri(secret, user.email))

    async def confirm_totp(self, user_id: int, code: str, client_ip: str = "") -> None:
        user = await self._require_user_id(user_id)
        if user.totp_pending_secret is None:
            raise InvalidRequestError("start setting up two-factor sign-in first")
        step = totp.matching_step(user.totp_pending_secret, code, self._clock())
        if step is None:
            raise InvalidRequestError(INVALID_CODE)
        await self._store.enable_totp(user.id, user.totp_pending_secret, step)
        await self._record("mfa_enabled", user, user.id, "", client_ip)

    async def disable_own_totp(self, user_id: int, code: str, client_ip: str = "") -> None:
        """An engineer turns their optional second factor off (needs a current code). Roles that
        require it can't: a super admin resets it instead."""
        user = await self._require_user_id(user_id)
        if user.role != "engineer":
            raise ForbiddenError("your role requires two-factor sign-in")
        if user.totp_secret is None:
            raise InvalidRequestError("two-factor sign-in is not set up")
        step = totp.matching_step(user.totp_secret, code, self._clock())
        if step is None or not await self._store.claim_totp_step(user.id, step):
            raise InvalidRequestError(INVALID_CODE)
        await self._store.disable_totp(user.id)
        await self._record("mfa_disabled", user, user.id, "", client_ip)

    async def reset_totp(self, actor: User, user_id: int, client_ip: str = "") -> None:
        """A super admin clears a user's second factor (a lost phone): their sessions end, and an
        admin must set it up again at their next login."""
        user = await self._require_user_id(user_id)
        await self._store.disable_totp(user.id)
        await self._store.end_sessions(user.id)
        await self._record("mfa_reset", actor, user.id, "", client_ip)

    # --- event log ------------------------------------------------------------------------

    async def list_events(
        self, before_id: int | None = None, limit: int = 100
    ) -> list[StoredAuthEvent]:
        if self._events is None:
            return []
        return await self._events.list_events(before_id, limit)

    async def prune_events(self) -> int:
        """Deletes the events older than AUDIT_EVENTS_RETENTION_DAYS; returns how many."""
        if self._events is None:
            return 0
        cutoff = self._clock() - timedelta(days=AUDIT_EVENTS_RETENTION_DAYS)
        return await self._events.prune_older_than(cutoff)

    async def _record(
        self,
        action: AuthAction,
        actor: User | int | None,
        target_id: int | None,
        detail: str = "",
        client_ip: str = "",
    ) -> None:
        """`actor` is who did it: the user when the caller has it (its role is recorded as is),
        else its id (the role is looked up), or None for nobody logged in."""
        if self._events is None:
            return
        actor_role: Role | None = None
        if isinstance(actor, User):
            actor_id: int | None = actor.id
            actor_role = actor.role
        else:
            actor_id = actor
            stored = await self._store.get_user(actor) if actor is not None else None
            actor_role = stored.role if stored is not None else None
        await self._events.record(
            AuthEvent(
                occurred_at=self._clock(),
                action=action,
                actor_user_id=actor_id,
                target_user_id=target_id,
                actor_role=actor_role,
                detail=detail,
                client_ip=client_ip,
            )
        )

    async def _require_user_id(self, user_id: int) -> StoredUser:
        user = await self._store.get_user(user_id)
        if user is None:
            raise NotFoundError(f"no user {user_id}")
        return user

    async def _require_user(self, email: str) -> User:
        user = await self._store.get_user_by_email(normalize_email(email))
        if user is None:
            raise NotFoundError(f"no user '{normalize_email(email)}'")
        return user


def _site_ids(site_ids: Sequence[int]) -> list[int]:
    if any(site_id <= 0 for site_id in site_ids):
        raise InvalidRequestError("site ids are positive integers")
    return sorted(set(site_ids))


def _check_email(email: str) -> None:
    if len(email) > EMAIL_MAX_LENGTH or not re.fullmatch(EMAIL_PATTERN, email):
        raise InvalidRequestError(f"'{email}' is not an email address (name@domain.tld)")


def login_account_key(email: str) -> str:
    """What the login limits count by: the SHA-256 of the normalized email as typed (known or
    not), so the typed text, sometimes a mistyped password, is never stored."""
    return hashlib.sha256(normalize_email(email).encode("utf-8")).hexdigest()


def _check_password(password: str, email: str) -> None:
    """The policy for a new password. Existing passwords keep working until next changed."""
    if len(password) < AUTH_PASSWORD_MIN_LENGTH:
        raise InvalidRequestError(
            f"the password needs at least {AUTH_PASSWORD_MIN_LENGTH} characters"
        )
    if len(set(password)) < AUTH_PASSWORD_MIN_DISTINCT_CHARACTERS:
        raise InvalidRequestError(
            f"the password needs at least {AUTH_PASSWORD_MIN_DISTINCT_CHARACTERS} different "
            "characters"
        )
    lowered = password.lower()
    if lowered in AUTH_PASSWORD_COMMON:
        raise InvalidRequestError("that password is too common; choose another")
    address = normalize_email(email)
    if lowered in {address, address.split("@", 1)[0]}:
        raise InvalidRequestError("the password can't be your email address")
