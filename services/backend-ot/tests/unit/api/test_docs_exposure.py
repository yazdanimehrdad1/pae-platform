"""The interactive API docs and the live schema are served only locally.

Invariant guarded: with DEPLOY_ENV=local, /docs, /redoc and /openapi.json answer; with dev or
prod they are 404, and the contract (app.openapi(), `make contract`) still renders.
"""

import httpx
import pytest

from app import create_app
from config import settings

DOC_PATHS = ("/docs", "/redoc", "/openapi.json")


class TestDocsExposure:
    @pytest.mark.parametrize(
        ("deploy_env", "status"), [("local", 200), ("dev", 404), ("prod", 404)]
    )
    async def test_docs_are_served_only_locally(
        self, monkeypatch: pytest.MonkeyPatch, deploy_env: str, status: int
    ) -> None:
        monkeypatch.setattr(settings, "deploy_env", deploy_env)
        app = create_app()
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            for path in DOC_PATHS:
                assert (await client.get(path)).status_code == status, path
        assert app.openapi()["paths"]
