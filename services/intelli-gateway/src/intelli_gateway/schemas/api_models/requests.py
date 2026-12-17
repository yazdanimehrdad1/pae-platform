"""Request bodies of the HTTP API."""

from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from intelli_gateway.constants.auth import AUTH_PASSWORD_MIN_LENGTH
from intelli_gateway.schemas.tools import JSONValue
from intelli_gateway.schemas.users import Role


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=8000)
    conversation_id: str | None = Field(
        default=None, description="Continue an earlier conversation; omit to start a new one."
    )


class FeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rating: Literal["up", "down"] | None = Field(description="null clears the feedback.")
    comment: str | None = Field(default=None, max_length=2000)


class ConversationRenameRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(
        min_length=1,
        max_length=200,
        pattern=r"\S",
        description="The new name; runs of whitespace become one space.",
    )


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=1, max_length=254, description="Case-insensitive.")
    password: str = Field(min_length=1, max_length=1024)
    code: str | None = Field(
        default=None,
        max_length=16,
        description="The authenticator app's 6-digit code, once two-factor sign-in is set up "
        "(a login without it answers 401 with code mfa_required).",
    )


class PreferenceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: JSONValue = Field(description="Any JSON value, at most 64 KiB serialized.")


class NoteCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=10_000)
    created_at: AwareDatetime | None = Field(
        default=None, description="Only to keep the dates of a note imported from the browser."
    )
    updated_at: AwareDatetime | None = Field(default=None, description="As created_at.")


class NoteUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=10_000)


class TrendOrderRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    trend_ids: list[int] = Field(description="Every one of your trend ids, in the new order.")


class UserCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(
        min_length=1,
        max_length=254,
        description="The sign-in name; stored lower-case (name@domain.tld)",
    )
    display_name: str = Field(min_length=1, max_length=200)
    role: Role
    password: str = Field(min_length=AUTH_PASSWORD_MIN_LENGTH, max_length=1024)
    all_sites: bool = Field(default=False, description="Every site (super admins always are).")
    site_ids: list[int] = Field(default_factory=list[int], description="The sites it works on.")


class UserUpdateRequest(BaseModel):
    """Only the fields given change."""

    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, min_length=1, max_length=200)
    role: Role | None = Field(default=None, description="A change also ends the user's sessions.")
    disabled: bool | None = Field(default=None, description="true also ends the user's sessions.")


class PasswordResetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str = Field(min_length=AUTH_PASSWORD_MIN_LENGTH, max_length=1024)


class SiteAccessRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    all_sites: bool = Field(description="Every site, now and future.")
    site_ids: list[int] = Field(
        default_factory=list[int], description="Without all_sites: the only sites it works on."
    )


class TotpCodeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=6, max_length=16, description="The authenticator app's code.")


class PasswordChangeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=1024)
    new_password: str = Field(min_length=AUTH_PASSWORD_MIN_LENGTH, max_length=1024)
