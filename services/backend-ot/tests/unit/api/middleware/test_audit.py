"""The audit middleware (api/middleware/audit.py).

Invariants guarded: every unsafe-method request that passed authentication is recorded once with
its subject, roles, method, route TEMPLATE, path params, site, status code (errors included) and
client address (X-Real-IP first); safe methods, unauthenticated requests (401) and calls without
a principal (the edge box) are not; a failing audit write never changes the response.
"""

import httpx
import pytest
from fastapi import APIRouter, Depends, FastAPI, Request

import api.middleware.audit as audit_middleware
from api.auth import authorize
from api.error_handling import AppErrorRoute, app_error_handler
from api.middleware.audit import record_audit_event
from constants.auth import AUTH_PERMISSION_EDIT_ALARMS, AUTH_ROLE_ENGINEER, AUTH_ROLE_SERVICE
from schemas.api_models.audit_events import AuditEventCreate
from unit.auth_tokens import FakeIssuer, role_headers
from utils.exceptions import AppError, NotFoundError


def build_app() -> FastAPI:
    router = APIRouter(
        prefix="/things",
        route_class=AppErrorRoute,
        dependencies=[Depends(authorize(AUTH_PERMISSION_EDIT_ALARMS))],
    )

    @router.get("/site/{site_id}/thing/{thing_id}")
    @router.put("/site/{site_id}/thing/{thing_id}")
    async def thing(site_id: int, thing_id: int) -> int:
        return thing_id

    @router.delete("/site/{site_id}/thing/{thing_id}")
    async def missing_thing(site_id: int, thing_id: int) -> int:
        raise NotFoundError("no such thing")

    @router.post("/streams")
    async def stream(request: Request) -> int:
        request.state.audit_site_id = 1001
        return 1

    open_router = APIRouter()

    @open_router.post("/open")
    async def open_route() -> int:
        return 1

    app = FastAPI()
    app.state.token_verifier = FakeIssuer().verifier()
    app.add_exception_handler(AppError, app_error_handler)
    app.middleware("http")(record_audit_event)
    app.include_router(router, prefix="/api")
    app.include_router(open_router, prefix="/api")
    return app


@pytest.fixture
def recorded(monkeypatch: pytest.MonkeyPatch) -> list[AuditEventCreate]:
    events: list[AuditEventCreate] = []

    async def insert(event: AuditEventCreate) -> None:
        events.append(event)

    monkeypatch.setattr(audit_middleware, "insert_audit_event", insert)
    return events


async def send(method: str, path: str, headers: dict[str, str]) -> httpx.Response:
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=build_app()), base_url="http://test") as client:
        return await client.request(method, path, headers=headers)


ENGINEER = role_headers(AUTH_ROLE_ENGINEER, site_ids=[1001])


class TestRecorded:
    async def test_a_change_is_recorded_with_its_route_template(self, recorded):
        response = await send("PUT", "/api/things/site/1001/thing/7", ENGINEER | {"X-Real-IP": "203.0.113.9"})
        assert response.status_code == 200
        assert recorded == [
            AuditEventCreate(
                subject="user-1",
                roles=[AUTH_ROLE_ENGINEER],
                method="PUT",
                route="/api/things/site/{site_id}/thing/{thing_id}",
                path_params={"site_id": "1001", "thing_id": "7"},
                site_id=1001,
                status_code=200,
                client_ip="203.0.113.9",
            )
        ]

    async def test_an_error_outcome_is_recorded(self, recorded):
        response = await send("DELETE", "/api/things/site/1001/thing/7", ENGINEER)
        assert response.status_code == 404
        assert [(event.status_code, event.client_ip) for event in recorded] == [(404, "127.0.0.1")]

    async def test_a_refused_request_is_recorded(self, recorded):
        service = role_headers(AUTH_ROLE_SERVICE)
        assert (await send("PUT", "/api/things/site/1001/thing/7", service)).status_code == 403
        assert [event.status_code for event in recorded] == [403]

    async def test_a_handler_can_name_the_site(self, recorded):
        await send("POST", "/api/things/streams", ENGINEER)
        assert [event.site_id for event in recorded] == [1001]


class TestNotRecorded:
    async def test_reads_are_not_recorded(self, recorded):
        assert (await send("GET", "/api/things/site/1001/thing/7", ENGINEER)).status_code == 200
        assert recorded == []

    async def test_unauthenticated_requests_are_not_recorded(self, recorded):
        assert (await send("PUT", "/api/things/site/1001/thing/7", {})).status_code == 401
        assert recorded == []

    async def test_calls_without_a_principal_are_not_recorded(self, recorded):
        assert (await send("POST", "/api/open", {})).status_code == 200
        assert recorded == []


class TestAuditFailure:
    async def test_a_failed_write_keeps_the_response(self, monkeypatch: pytest.MonkeyPatch):
        async def failing_insert(event: AuditEventCreate) -> None:
            raise OSError("database down")

        monkeypatch.setattr(audit_middleware, "insert_audit_event", failing_insert)
        assert (await send("PUT", "/api/things/site/1001/thing/7", ENGINEER)).status_code == 200
