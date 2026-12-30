"""Service errors. The API layer maps them to HTTP status codes; nothing here knows about HTTP.

`str(error)` is the detail for logs and the CLIs. A client sees it only when `public_message` is
None: the 4xx errors, whose messages are written for the user ("site not found"). The errors
about systems this service depends on (503) carry a `public_message` instead (a class default,
or a more specific one given at the raise), so backend-ot paths, status codes and setting names
stay in the log.
"""


class GatewayError(Exception):
    """Base class for errors this service raises on purpose."""

    public_message: str | None = None
    # A machine-readable reason clients may act on (sent as the error body's `code`).
    code: str | None = None

    def __init__(self, message: str, *, public_message: str | None = None) -> None:
        super().__init__(message)
        if public_message is not None:
            self.public_message = public_message


class NotFoundError(GatewayError):
    pass


class ForbiddenError(GatewayError):
    pass


class MfaSetupRequiredError(ForbiddenError):
    """The account's role needs a second factor that isn't set up yet."""

    code = "mfa_setup_required"


class UnauthorizedError(GatewayError):
    """No valid session (or wrong login): the API maps it to 401."""


class MfaRequiredError(UnauthorizedError):
    """The password was right; the account's second factor (a TOTP code) is still needed."""

    code = "mfa_required"


class ConflictError(GatewayError):
    """The request clashes with what is stored (e.g. a email that is taken): 409."""


class LLMUnavailableError(GatewayError):
    """Claude could not be reached or rejected the request (auth, rate limit, outage)."""

    public_message = "The AI is unavailable right now. Try again later."


class ConfigurationError(GatewayError):
    public_message = "This feature is not set up on this server. Ask your administrator."


class UpstreamUnavailableError(GatewayError):
    """A system this service reads from failed or returned something unexpected. The API maps
    it to 503; inside a tool call it becomes an error result Claude can explain."""

    public_message = "A system this depends on is unavailable right now. Try again later."


class BackendOtError(UpstreamUnavailableError):
    public_message = "Site data is unavailable right now. Try again in a few minutes."


class ProviderError(UpstreamUnavailableError):
    """A forecast source (weather API or PV-power API) failed or returned something unusable.
    Every source raises this, whatever went wrong, so the facade can fall back to the next one."""

    public_message = "The weather forecast is unavailable right now. Try again later."


class UtilityRateSourceError(UpstreamUnavailableError):
    """The utility rate database failed, refused the key or returned something unusable."""

    public_message = "The utility rate database is unavailable right now. Try again later."


class InvalidRequestError(GatewayError):
    """A request that is well-formed but can't be served as asked (e.g. a resolution the stored
    forecast can't be resampled to). The API maps it to 422."""


class RateLimitedError(GatewayError):
    """The user asked too often (hourly quota) or already has an ask running: 429, with
    Retry-After when `retry_after_s` is known."""

    def __init__(self, message: str, retry_after_s: int | None = None) -> None:
        super().__init__(message)
        self.retry_after_s = retry_after_s
