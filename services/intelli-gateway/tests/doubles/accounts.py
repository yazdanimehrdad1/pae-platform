"""Test accounts whose role requires a second factor (admin, super admin): created and enrolled
through AuthService's own TOTP setup, with an Authenticator that computes their login codes the
way an authenticator app does."""

from dataclasses import dataclass, field

from intelli_gateway.auth import totp
from intelli_gateway.auth.service import AuthService
from intelli_gateway.schemas.users import Role, User


@dataclass
class Authenticator:
    """The account's authenticator app. Each code it gives is for a time step not used yet (a
    used step is refused as a replay), within the one step of drift the server accepts; tests
    run on a frozen clock, so a few codes are available per instant."""

    auth: AuthService
    secret: str
    last_step: int
    codes_given: list[str] = field(default_factory=list[str])

    def code(self) -> str:
        now_step = totp.time_step(self.auth.now())
        step = max(self.last_step + 1, now_step - 1)
        if step > now_step + 1:
            raise AssertionError("no unused code left at this time: advance the clock")
        self.last_step = step
        code = totp.code_at(self.secret, step)
        self.codes_given.append(code)
        return code


async def create_admin(
    auth: AuthService,
    email: str,
    display_name: str,
    password: str,
    role: Role = "super_admin",
    *,
    all_sites: bool = False,
    site_ids: list[int] | None = None,
) -> tuple[User, Authenticator]:
    """An admin or super admin with its second factor set up. Its setup used the oldest code the
    server still accepts, so the next ones stay free for logins."""
    user = await auth.create_user(
        email, display_name, role, password, all_sites=all_sites, site_ids=site_ids or []
    )
    setup = await auth.start_totp(user.id)
    first_step = totp.time_step(auth.now()) - 1
    await auth.confirm_totp(user.id, totp.code_at(setup.secret, first_step))
    return await auth.get_user(user.id), Authenticator(auth, setup.secret, first_step)
