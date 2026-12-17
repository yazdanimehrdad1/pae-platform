"""The interactive API docs and the live schema are served only locally.

Invariant guarded: with DEPLOY_ENV=local, /docs, /redoc and /openapi.json answer; with dev or
prod they are 404, and the contract (app.openapi(), `make contract`) still renders.
"""

import pytest
from fastapi.testclient import TestClient

from powerflow.app import create_app
from powerflow.settings import settings
from powerflow.storage import InMemoryConfigRepository

DOC_PATHS = ("/docs", "/redoc", "/openapi.json")


@pytest.mark.parametrize(("deploy_env", "status"), [("local", 200), ("dev", 404), ("prod", 404)])
def test_docs_are_served_only_locally(
    monkeypatch: pytest.MonkeyPatch, deploy_env: str, status: int
) -> None:
    monkeypatch.setattr(settings, "deploy_env", deploy_env)
    app = create_app(repository=InMemoryConfigRepository())
    client = TestClient(app)  # not entered: no lifespan, no engine; the docs routes need none
    for path in DOC_PATHS:
        assert client.get(path).status_code == status, path
    assert app.openapi()["paths"]
