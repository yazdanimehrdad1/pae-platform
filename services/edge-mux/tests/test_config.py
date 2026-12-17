"""The box's cloud address must be HTTPS, because the box sends its token on every call.

Invariant guarded: an http:// EDGE_CLOUD_URL is accepted only for the machine itself and the dev
stack's host names, or with EDGE_ALLOW_PLAIN_HTTP=true; https:// is always accepted; anything
that is not an http(s) URL is refused.
"""

import pytest
from pydantic import ValidationError

from edge_mux.config import Settings


def settings_for(url: str, **extra: str) -> Settings:
    return Settings.model_validate({"EDGE_CLOUD_URL": url, **extra})


class TestCloudUrl:
    @pytest.mark.parametrize(
        "url",
        [
            "https://plusdas.example.com",
            "https://136.115.89.60",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://[::1]:5173",
            "http://host.docker.internal:5173",
            "http://web-plusdas:8080",
        ],
    )
    def test_https_or_a_local_host_is_accepted(self, url: str) -> None:
        assert settings_for(url).cloud_url == url

    @pytest.mark.parametrize("url", ["http://136.115.89.60", "http://plusdas.example.com"])
    def test_plain_http_to_another_host_is_refused(self, url: str) -> None:
        with pytest.raises(ValidationError, match="must use https"):
            settings_for(url)

    def test_plain_http_can_be_allowed_explicitly(self) -> None:
        url = "http://136.115.89.60"
        assert settings_for(url, EDGE_ALLOW_PLAIN_HTTP="true").cloud_url == url

    @pytest.mark.parametrize("url", ["ftp://plusdas.example.com", "plusdas.example.com", "https://"])
    def test_a_non_http_url_is_refused(self, url: str) -> None:
        with pytest.raises(ValidationError, match="http\\(s\\) URL"):
            settings_for(url)
