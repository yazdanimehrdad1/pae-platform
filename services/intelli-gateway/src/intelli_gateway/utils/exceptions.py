"""Service errors. The API layer maps them to HTTP status codes; nothing here knows about HTTP."""


class GatewayError(Exception):
    """Base class for errors this service raises on purpose."""


class NotFoundError(GatewayError):
    pass


class ForbiddenError(GatewayError):
    pass


class UnauthorizedError(GatewayError):
    """No valid session (or wrong login): the API maps it to 401."""


class ConflictError(GatewayError):
    """The request clashes with what is stored (e.g. a email that is taken): 409."""


class LLMUnavailableError(GatewayError):
    """Claude could not be reached or rejected the request (auth, rate limit, outage)."""


class ConfigurationError(GatewayError):
    pass


class UpstreamUnavailableError(GatewayError):
    """A system this service reads from failed or returned something unexpected. The API maps
    it to 503; inside a tool call it becomes an error result Claude can explain."""


class BackendOtError(UpstreamUnavailableError):
    pass


class ProviderError(UpstreamUnavailableError):
    """A forecast source (weather API or PV-power API) failed or returned something unusable.
    Every source raises this, whatever went wrong, so the facade can fall back to the next one."""


class InvalidRequestError(GatewayError):
    """A request that is well-formed but can't be served as asked (e.g. a resolution the stored
    forecast can't be resampled to). The API maps it to 422."""


class RateLimitedError(GatewayError):
    """The user asked too often (hourly quota) or already has an ask running: 429, with
    Retry-After when `retry_after_s` is known."""

    def __init__(self, message: str, retry_after_s: int | None = None) -> None:
        super().__init__(message)
        self.retry_after_s = retry_after_s
