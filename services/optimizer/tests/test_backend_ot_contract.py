"""
The optimizer's partial models of backend-ot's answers agree with backend-ot's published contract.

Invariants guarded: the routes and query parameters the client uses exist; every field the
models read exists in the response schema of the route it comes from, and every field they
require is one backend-ot always sends.
"""

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from optimizer.schemas.backend_ot import (
    BackendOtSite,
    PointTimeseries,
    TimeseriesReading,
    TimeseriesResponse,
)

OPENAPI = Path(__file__).resolve().parents[3] / "contracts" / "openapi" / "backend-ot.openapi.json"
SPEC: dict[str, Any] = json.loads(OPENAPI.read_text(encoding="utf-8"))
SCHEMAS: dict[str, Any] = SPEC["components"]["schemas"]

SITE_PATH = "/api/sites/{site_id}"
TIMESERIES_PATH = "/api/device-point-readings/timeseries/site/{site_id}/device/{device_id}"


def ref_name(schema: dict[str, Any]) -> str:
    return str(schema["$ref"]).rsplit("/", 1)[-1]


def response_schema(path: str) -> str:
    content = SPEC["paths"][path]["get"]["responses"]["200"]["content"]["application/json"]
    return ref_name(content["schema"])


def property_ref(schema_name: str, field: str) -> str:
    """The schema a property points at: directly, as a dict's values, or as a list's items."""
    prop = SCHEMAS[schema_name]["properties"][field]
    for key in ("additionalProperties", "items"):
        if key in prop:
            return ref_name(prop[key])
    return ref_name(prop)


def schema_pairs() -> list[tuple[type[BaseModel], str]]:
    timeseries = response_schema(TIMESERIES_PATH)
    point = property_ref(timeseries, "readings")
    reading = property_ref(point, "timeseries")
    return [
        (BackendOtSite, response_schema(SITE_PATH)),
        (TimeseriesResponse, timeseries),
        (PointTimeseries, point),
        (TimeseriesReading, reading),
    ]


@pytest.mark.parametrize(("model", "schema_name"), schema_pairs(), ids=lambda item: str(item))
def test_models_fit_what_backend_ot_sends(model: type[BaseModel], schema_name: str) -> None:
    schema = SCHEMAS[schema_name]
    properties: dict[str, Any] = schema["properties"]
    required = set(schema.get("required", []))
    mirror_fields = set(model.model_fields)
    assert mirror_fields <= set(properties), (
        f"not in the contract: {mirror_fields - set(properties)}"
    )
    mirror_required = {name for name, field in model.model_fields.items() if field.is_required()}
    always_sent = required | {name for name, prop in properties.items() if "default" in prop}
    assert mirror_required <= always_sent, f"maybe missing: {mirror_required - always_sent}"


@pytest.mark.parametrize(
    ("path", "parameters"),
    [
        (SITE_PATH, {"site_id"}),
        (
            TIMESERIES_PATH,
            {"site_id", "device_id", "point_ids", "start_time", "end_time", "max_points"},
        ),
    ],
)
def test_routes_and_parameters_exist(path: str, parameters: set[str]) -> None:
    operation = SPEC["paths"][path]["get"]
    names = {parameter["name"] for parameter in operation.get("parameters", [])}
    assert parameters <= names, f"backend-ot doesn't take: {parameters - names}"
