"""The retry policy of the outbound HTTP clients (backend-ot, Open-Meteo): exponential backoff on
transport errors (connect/read errors, timeouts) and 5xx, and on 429 where the caller asks for it.
Other 4xx are never retried. The last error is re-raised for the caller to map."""

import httpx
from tenacity import AsyncRetrying, retry_if_exception, stop_after_attempt, wait_exponential


def is_retryable_http_error(error: BaseException, *, retry_rate_limited: bool) -> bool:
    if isinstance(error, httpx.TransportError):  # connect/read errors and timeouts
        return True
    if isinstance(error, httpx.HTTPStatusError):
        status = error.response.status_code
        return status >= 500 or (retry_rate_limited and status == 429)
    return False


def http_retrying(
    attempts: int, max_wait_s: float, *, retry_rate_limited: bool = False
) -> AsyncRetrying:
    """Use as `async for attempt in http_retrying(...): with attempt: ...`."""
    return AsyncRetrying(
        stop=stop_after_attempt(attempts),
        wait=wait_exponential(multiplier=0.5, max=max_wait_s),
        retry=retry_if_exception(
            lambda error: is_retryable_http_error(error, retry_rate_limited=retry_rate_limited)
        ),
        reraise=True,
    )
