"""Response bodies of the HTTP API (the published contract)."""

from typing import Literal

from pydantic import AwareDatetime, BaseModel, Field

from intelli_gateway.schemas.tools import JSONValue
from intelli_gateway.schemas.users import Role


class ToolCallResponse(BaseModel):
    name: str
    args: dict[str, JSONValue]
    summary: str = Field(description="The start of the tool result, for display and debugging.")
    duration_ms: float
    is_error: bool


class UsageResponse(BaseModel):
    input_tokens: int
    output_tokens: int
    cache_read_input_tokens: int
    cache_creation_input_tokens: int


class AskResponse(BaseModel):
    conversation_id: str
    turn_id: int = Field(description="This answer's id: for feedback on it.")
    created_at: AwareDatetime = Field(description="When it was asked (UTC).")
    answer: str
    stop_reason: str = Field(
        description="end_turn (normal), max_tokens, refusal, max_iterations or timeout."
    )
    iterations: int
    model: str | None
    tool_calls: list[ToolCallResponse]
    usage: UsageResponse


class TurnResponse(BaseModel):
    """One question and its answer in a saved conversation."""

    turn_id: int
    position: int = Field(description="0 for the conversation's first question.")
    question: str
    answer: str
    stop_reason: str
    model: str | None
    tool_calls: list[ToolCallResponse] = Field(
        description="What the AI read to answer (tools and their arguments; not the values)."
    )
    usage: UsageResponse
    duration_ms: float
    created_at: AwareDatetime
    site_local_time: str = Field(
        description="The site's local time when asked (ISO 8601 with its offset)."
    )
    feedback: Literal["up", "down"] | None
    feedback_comment: str | None
    feedback_at: AwareDatetime | None


class ConversationSummaryResponse(BaseModel):
    conversation_id: str
    site_id: int
    title: str = Field(description="The first question, shortened, unless the user renamed it.")
    created_at: AwareDatetime
    updated_at: AwareDatetime
    turns: int = Field(description="How many questions it holds.")


class ConversationResponse(BaseModel):
    conversation_id: str
    site_id: int
    title: str
    created_at: AwareDatetime
    updated_at: AwareDatetime
    turns: list[TurnResponse]


class SiteResponse(BaseModel):
    site_id: int
    name: str
    description: str | None
    capacity_kw: float | None
    timezone: str


class ToolSpecResponse(BaseModel):
    name: str
    description: str
    input_schema: dict[str, JSONValue]


class ErrorResponse(BaseModel):
    detail: str
    # The request's id (also the X-Request-Id header): quote it to find the server's log entry.
    request_id: str | None = None
    # A reason a client may act on, when there is one: `mfa_required` (log in again with the
    # authenticator code), `mfa_setup_required` (set up two-factor sign-in first).
    code: str | None = None


class HealthResponse(BaseModel):
    ok: bool


class ReadinessResponse(BaseModel):
    ok: bool
    database: Literal["ok", "unavailable"] = Field(description="Whether its own Postgres answers.")


class MeResponse(BaseModel):
    """The logged-in user."""

    id: int
    email: str
    display_name: str
    role: Role
    all_sites: bool = Field(default=False, description="Works on every site.")
    site_ids: list[int] = Field(default_factory=list[int], description="Else, these sites only.")
    mfa_enabled: bool = Field(default=False, description="Two-factor sign-in is set up.")
    mfa_setup_required: bool = Field(
        default=False,
        description="The role needs two-factor sign-in and it isn't set up: until it is, only "
        "setting it up (and logging out) works.",
    )


class UserResponse(BaseModel):
    """An account, as a super admin sees it (never its password or second-factor secret)."""

    id: int
    email: str
    display_name: str
    role: Role
    disabled: bool
    created_at: AwareDatetime
    last_login_at: AwareDatetime | None
    all_sites: bool = False
    site_ids: list[int] = Field(default_factory=list[int])
    mfa_enabled: bool = False


class TotpSetupResponse(BaseModel):
    """A second factor being set up: add it to an authenticator app, then confirm a code."""

    secret: str = Field(description="To type into the app (base32).")
    uri: str = Field(description="The otpauth:// URI (what a QR code holds).")


class SessionResponse(BaseModel):
    """One of your logged-in browsers."""

    session_id: str
    created_at: AwareDatetime
    last_seen_at: AwareDatetime
    expires_at: AwareDatetime
    user_agent: str
    client_ip: str
    current: bool = Field(description="The session making this request.")


class SessionsEndedResponse(BaseModel):
    ended: int


class AuditEvent(BaseModel):
    """One audit event in the standard shape every service serves (the same as backend-ot's):
    here, a login, logout or account change from the auth event log."""

    id: int = Field(
        description="Increasing per service; pass it as `before` for the next, older page."
    )
    occurred_at: AwareDatetime = Field(description="When it happened (UTC).")
    source: str = Field(description="The service that recorded it.")
    actor: str | None = Field(
        description="The token subject of who did it; null when nobody was logged in."
    )
    actor_roles: list[str] = Field(
        description="The actor's roles when it happened; empty when unknown or no actor."
    )
    action: str = Field(description="What happened (login, login_failed, user_updated, ...).")
    target: str = Field(description="The kind of thing it was done to; empty when none.")
    target_params: dict[str, str] = Field(
        description="Which one it was done to (e.g. user_id); empty when no target."
    )
    site_id: int | None = Field(description="The site it concerns; null when none.")
    outcome: Literal["ok", "refused", "error"] = Field(
        description="ok, refused (e.g. a failed login) or error."
    )
    detail: str = Field(description="Short facts about it; never secrets.")
    client_ip: str | None = Field(description="The client's address; null when unknown.")


class AuditEventsPage(BaseModel):
    """A page of audit events, newest first."""

    events: list[AuditEvent] = Field(description="Newest first.")
    next_before: int | None = Field(
        description="Pass as `before` for the next, older page; null on the last page."
    )
