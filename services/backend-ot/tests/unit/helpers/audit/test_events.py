"""Unit tests for helpers/audit/events.py: a stored audit_events row becomes the standard AuditEvent
shared with intelli-gateway.

Guards: POST -> create, PUT/PATCH -> update, DELETE -> delete; status < 400 ok, 4xx refused, 5xx
error; detail is "HTTP <status>"; source is always backend-ot; every stored field lands in its
standard field, and the standard field names and order don't drift.
"""

from datetime import UTC, datetime

import pytest

from constants.audit import AUDIT_EVENTS_SOURCE
from helpers.audit.events import audit_action, audit_detail, audit_outcome, to_audit_event
from schemas.api_models.audit_events import AuditEvent, AuditEventStored

STANDARD_FIELDS = [
    "id",
    "occurred_at",
    "source",
    "actor",
    "actor_roles",
    "action",
    "target",
    "target_params",
    "site_id",
    "outcome",
    "detail",
    "client_ip",
]


def stored(**changes: object) -> AuditEventStored:
    base = AuditEventStored(
        id=42,
        occurred_at=datetime(2026, 12, 1, 8, 30, tzinfo=UTC),
        subject="user-7",
        roles=["site_admin", "engineer"],
        method="PUT",
        route="/api/devices/site/{site_id}/devices/{device_id}",
        path_params={"site_id": "1001", "device_id": "5"},
        site_id=1001,
        status_code=200,
        client_ip="203.0.113.5",
    )
    return base.model_copy(update=changes)


class TestAction:
    @pytest.mark.parametrize(
        ("method", "action"),
        [("POST", "create"), ("PUT", "update"), ("PATCH", "update"), ("DELETE", "delete")],
    )
    def test_each_recorded_method(self, method: str, action: str) -> None:
        assert audit_action(method) == action

    def test_lower_case_method(self) -> None:
        assert audit_action("delete") == "delete"

    def test_an_unexpected_method_is_not_guessed(self) -> None:
        assert audit_action("OPTIONS") == "options"


class TestOutcome:
    @pytest.mark.parametrize(
        ("status_code", "outcome"),
        [
            (200, "ok"),
            (201, "ok"),
            (204, "ok"),
            (399, "ok"),
            (400, "refused"),
            (403, "refused"),
            (404, "refused"),
            (499, "refused"),
            (500, "error"),
            (503, "error"),
        ],
    )
    def test_by_status(self, status_code: int, outcome: str) -> None:
        assert audit_outcome(status_code) == outcome


class TestDetail:
    @pytest.mark.parametrize("status_code", [200, 404, 500])
    def test_is_the_http_status(self, status_code: int) -> None:
        assert audit_detail(status_code) == f"HTTP {status_code}"


class TestToAuditEvent:
    def test_maps_every_field(self) -> None:
        event = to_audit_event(stored())

        assert event == AuditEvent(
            id=42,
            occurred_at=datetime(2026, 12, 1, 8, 30, tzinfo=UTC),
            source=AUDIT_EVENTS_SOURCE,
            actor="user-7",
            actor_roles=["site_admin", "engineer"],
            action="update",
            target="/api/devices/site/{site_id}/devices/{device_id}",
            target_params={"site_id": "1001", "device_id": "5"},
            site_id=1001,
            outcome="ok",
            detail="HTTP 200",
            client_ip="203.0.113.5",
        )
        assert event.source == "backend-ot"

    def test_a_refused_delete_of_no_site(self) -> None:
        event = to_audit_event(
            stored(method="DELETE", status_code=404, site_id=None, client_ip=None, roles=[])
        )

        assert (event.action, event.outcome, event.detail) == ("delete", "refused", "HTTP 404")
        assert (event.site_id, event.client_ip, event.actor_roles) == (None, None, [])

    def test_a_failed_create(self) -> None:
        event = to_audit_event(stored(method="POST", status_code=500))

        assert (event.action, event.outcome, event.detail) == ("create", "error", "HTTP 500")


class TestStandardShape:
    def test_field_names_and_order(self) -> None:
        assert list(AuditEvent.model_fields) == STANDARD_FIELDS

    def test_every_field_is_required_and_described(self) -> None:
        for name, field in AuditEvent.model_fields.items():
            assert field.is_required(), name
            assert field.description, name

    def test_a_naive_time_is_rejected(self) -> None:
        with pytest.raises(ValueError):
            to_audit_event(stored(occurred_at=datetime(2026, 12, 1, 8, 30)))
