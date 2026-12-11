"""
The box's mirrors of backend-ot's /api/edge models agree with backend-ot's published contract.

Invariants guarded: every field the box reads exists in the contract, and every field it requires is
one backend-ot always sends; every field the box sends exists in the contract, and it sends every
field backend-ot requires; the routes it calls exist with the methods it uses.
"""

import json
from pathlib import Path

import pytest
from pydantic import BaseModel

from edge_collector.schemas.backend_ot import (
    DeviceScanRanges,
    EdgeDeviceBatch,
    EdgeDeviceStatus,
    EdgeFingerprintResponse,
    EdgePointValue,
    EdgePollDevice,
    EdgePollPlan,
    EdgePollPoint,
    EdgeReadingsResult,
    EdgeReadingsUpload,
    EdgeStatusReport,
    EdgeStatusResult,
    RegisterRange,
)

OPENAPI = Path(__file__).resolve().parents[3] / "contracts" / "openapi" / "backend-ot.openapi.json"
SPEC = json.loads(OPENAPI.read_text(encoding="utf-8"))
SCHEMAS = SPEC["components"]["schemas"]

READ: list[type[BaseModel]] = [
    EdgePollPlan, EdgePollDevice, EdgePollPoint, DeviceScanRanges, RegisterRange,
    EdgeFingerprintResponse, EdgeReadingsResult, EdgeStatusResult,
]
SENT: list[type[BaseModel]] = [EdgeReadingsUpload, EdgeDeviceBatch, EdgePointValue, EdgeStatusReport, EdgeDeviceStatus]


def contract_fields(model: type[BaseModel]) -> tuple[set[str], set[str]]:
    schema = SCHEMAS[model.__name__]
    return set(schema["properties"]), set(schema.get("required", []))


@pytest.mark.parametrize("model", READ, ids=lambda model: model.__name__)
def test_read_models_fit_what_backend_ot_sends(model: type[BaseModel]) -> None:
    properties, required = contract_fields(model)
    mirror_fields = set(model.model_fields)
    assert mirror_fields <= properties, f"not in the contract: {mirror_fields - properties}"
    mirror_required = {name for name, field in model.model_fields.items() if field.is_required()}
    # A field the box requires must be one backend-ot always sends (required, or with a default it fills).
    always_sent = required | {name for name in properties if "default" in SCHEMAS[model.__name__]["properties"][name]}
    assert mirror_required <= always_sent, f"maybe missing from backend-ot: {mirror_required - always_sent}"


@pytest.mark.parametrize("model", SENT, ids=lambda model: model.__name__)
def test_sent_models_fit_what_backend_ot_accepts(model: type[BaseModel]) -> None:
    properties, required = contract_fields(model)
    mirror_fields = set(model.model_fields)
    assert mirror_fields <= properties, f"backend-ot doesn't accept: {mirror_fields - properties}"
    assert required <= mirror_fields, f"backend-ot requires: {required - mirror_fields}"


@pytest.mark.parametrize(
    ("path", "method"),
    [
        ("/api/edge/poll-plan", "get"),
        ("/api/edge/poll-plan/fingerprint", "get"),
        ("/api/edge/readings", "post"),
        ("/api/edge/status", "post"),
    ],
)
def test_routes_exist(path: str, method: str) -> None:
    assert method in SPEC["paths"][path]


def test_read_states_match_the_contract() -> None:
    contract_states = set(SCHEMAS["EdgeDeviceStatus"]["properties"]["state"]["enum"])
    assert contract_states == {"ok", "partial", "failing"}
