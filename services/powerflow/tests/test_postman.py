"""The committed Postman collection covers every route and matches what the script generates."""

import importlib.util
import json
from types import ModuleType

from conftest import SERVICE_ROOT
from pydantic import TypeAdapter

from powerflow.app import create_app
from powerflow.conditions import ConditionChange
from powerflow.conditions.scenario import EventScenario
from powerflow.core.auto_dispatch import AutoDispatchRequest
from powerflow.core.battery import BessBatteryRequest
from powerflow.core.random_events import RandomEventsRequest
from powerflow.core.run_presets import RunPresetRequest
from powerflow.core.setpoints import BessSetpointRequest, PvSetpointRequest
from powerflow.interfaces.http.routes_conditions import StartScenarioRequest, StopScenarioRequest
from powerflow.interfaces.http.routes_library import SiteDuplicateRequest
from powerflow.interfaces.http.routes_sim import SpeedRequest, StartRequest
from powerflow.profiles import ProfileKind, parse_profile_csv
from powerflow.site_config import SiteConfig


def load_exporter() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "export_postman", SERVICE_ROOT / "scripts" / "export_postman.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_collection_is_current() -> None:
    exporter = load_exporter()
    committed = exporter.OUTPUT.read_text(encoding="utf-8")
    assert committed == exporter.render_collection(), "stale: run `make postman`"


def test_every_route_has_a_request() -> None:
    collection = json.loads(load_exporter().render_collection())
    requests = {
        (item["request"]["method"], "/" + "/".join(item["request"]["url"]["path"]))
        for folder in collection["item"]
        for item in folder["item"]
    }
    routes = {
        (
            method.upper(),
            "/"
            + "/".join(
                f":{part[1:-1]}" if part.startswith("{") else part
                for part in path.strip("/").split("/")
            ),
        )
        for path, operations in create_app().openapi()["paths"].items()
        for method in operations
    }
    assert requests == routes


def test_example_bodies_are_valid() -> None:
    """Every example body is accepted by the model its endpoint validates with."""
    validators = {
        ("PUT", "assets/bess/:asset_id/setpoint"): BessSetpointRequest.model_validate_json,
        ("PUT", "assets/bess/:asset_id/battery"): BessBatteryRequest.model_validate_json,
        ("PUT", "assets/pv/:asset_id/setpoint"): PvSetpointRequest.model_validate_json,
        ("PUT", "sites/:name"): SiteConfig.model_validate_json,
        ("POST", "sites/:name/check"): SiteConfig.model_validate_json,
        ("POST", "sites/:name/duplicate"): SiteDuplicateRequest.model_validate_json,
        ("POST", "sim/conditions"): TypeAdapter(ConditionChange).validate_json,
        ("POST", "sim/start"): StartRequest.model_validate_json,
        ("PUT", "sim/speed"): SpeedRequest.model_validate_json,
        ("PUT", "sim/auto-dispatch"): AutoDispatchRequest.model_validate_json,
        ("PUT", "sim/run-preset"): RunPresetRequest.model_validate_json,
        ("PUT", "sim/random-events"): RandomEventsRequest.model_validate_json,
        ("POST", "sim/event-scenario/start"): StartScenarioRequest.model_validate_json,
        ("POST", "sim/event-scenario/stop"): StopScenarioRequest.model_validate_json,
        ("PUT", "sites/:site/event-scenarios/:name"): EventScenario.model_validate_json,
    }
    collection = json.loads(load_exporter().render_collection())
    checked = 0
    for folder in collection["item"]:
        for item in folder["item"]:
            request = item["request"]
            body = request.get("body")
            if body is None:
                continue
            path = request["url"]["path"]
            if request["header"][0]["value"] == "text/csv":
                parse_profile_csv(body["raw"], ProfileKind.LOAD, loop=True)
            else:
                validate = validators[(request["method"], "/".join(path[1:]))]
                validate(body["raw"])
            checked += 1
    # BESS/PV setpoints, a BESS battery override, a site (+ its check and a duplicate), a
    # condition, start, speed, auto dispatch, a run preset, random events, a scenario + its
    # start, a CSV
    assert checked == 16
