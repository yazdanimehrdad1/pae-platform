"""Logging setup.

Invariant guarded: the HTTP client libraries never log at INFO or below, whatever LOG_LEVEL says,
because the URLs they log can carry an API key (Open-Meteo's `apikey` query parameter).
"""

import logging
from collections.abc import Iterator

import pytest

from intelli_gateway.utils.logger import URL_LOGGING_LIBRARIES, configure_logging


@pytest.fixture
def restore_loggers() -> Iterator[None]:
    names = ("", "intelli_gateway", *URL_LOGGING_LIBRARIES)
    saved = {
        name: (logging.getLogger(name).level, list(logging.getLogger(name).handlers))
        for name in names
    }
    yield
    for name, (level, handlers) in saved.items():
        logging.getLogger(name).setLevel(level)
        logging.getLogger(name).handlers = handlers


@pytest.mark.usefixtures("restore_loggers")
@pytest.mark.parametrize("level", ["DEBUG", "INFO"])
def test_http_client_libraries_never_log_request_urls(level: str) -> None:
    logging.getLogger().setLevel(logging.DEBUG)  # as if root logging were configured later
    configure_logging(level)
    assert logging.getLogger("intelli_gateway").isEnabledFor(logging.getLevelName(level))
    for library in ("httpx", "httpcore"):
        assert not logging.getLogger(library).isEnabledFor(logging.INFO)
