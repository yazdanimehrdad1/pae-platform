"""Access-token subjects and the published key set (services/identity/)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

# Which sites a token covers: every site, or only `site_ids`.
SiteAccess = Literal["all", "granted"]


class TokenSubject(BaseModel):
    """Who an access token speaks for: a logged-in user's session."""

    model_config = ConfigDict(frozen=True)

    user_id: int
    roles: tuple[str, ...]
    site_access: SiteAccess
    site_ids: tuple[int, ...] = ()
    # The session the token was minted from (a hash prefix, never the cookie's token).
    session_id: str
