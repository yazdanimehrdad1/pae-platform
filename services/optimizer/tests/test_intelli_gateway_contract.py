"""
The optimizer's mirror of intelli-gateway's utility rate (what the page posts to import a tariff)
agrees with intelli-gateway's published contract.

Invariants guarded: the route the page reads the rate from exists and answers `UtilityRate`;
every field the mirror reads exists in the gateway's schema (recursively, through the charge
models), and every field the mirror requires is one the gateway always sends.
"""

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from optimizer.schemas.intelli_gateway import (
    GatewayDemandCharges,
    GatewayEnergyCharges,
    GatewayFixedCharge,
    GatewayFlatDemandCharges,
    GatewayRateTier,
    GatewayTouSchedule,
    GatewayUtilityRate,
)

OPENAPI = (
    Path(__file__).resolve().parents[3] / "contracts" / "openapi" / "intelli-gateway.openapi.json"
)
SPEC: dict[str, Any] = json.loads(OPENAPI.read_text(encoding="utf-8"))
SCHEMAS: dict[str, Any] = SPEC["components"]["schemas"]
RATE_PATH = "/api/v1/utility-rates/{label}"


def test_the_rate_route_answers_utility_rate() -> None:
    content = SPEC["paths"][RATE_PATH]["get"]["responses"]["200"]["content"]["application/json"]
    assert content["schema"]["$ref"].rsplit("/", 1)[-1] == "UtilityRate"


@pytest.mark.parametrize(
    ("model", "schema_name"),
    [
        (GatewayUtilityRate, "UtilityRate"),
        (GatewayEnergyCharges, "EnergyCharges"),
        (GatewayDemandCharges, "DemandCharges"),
        (GatewayFlatDemandCharges, "FlatDemandCharges"),
        (GatewayFixedCharge, "FixedCharge"),
        (GatewayTouSchedule, "TouSchedule"),
        (GatewayRateTier, "RateTier"),
    ],
    ids=lambda item: str(item),
)
def test_mirror_fits_what_the_gateway_sends(model: type[BaseModel], schema_name: str) -> None:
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
