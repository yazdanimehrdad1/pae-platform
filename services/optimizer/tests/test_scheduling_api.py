"""The backtest API end to end, in process: the load and PV from the fake historian, the tariff
from the library (the sizing API's fixture: flat $0.12/kWh and $15/kW-month)."""

from datetime import timedelta
from typing import Any

from test_sizing_api import LOAD_POINT, PV_POINT, START, TARIFF, make_api

from optimizer.schemas.backtest import BacktestResponse

BACKTEST_START = START + timedelta(days=2)
DAYS = 3


def historian(point_id: int, device_id: int) -> dict[str, Any]:
    # The window is the request's own; the backtest replaces it with its days.
    return {
        "kind": "historian",
        "site_id": 7,
        "components": [{"device_id": device_id, "point_id": point_id}],
        "start": START.isoformat(),
        "end": (START + timedelta(days=1)).isoformat(),
    }


def backtest_request(**changes: Any) -> dict[str, Any]:
    request: dict[str, Any] = {
        "load": historian(LOAD_POINT, 1),
        "pv": historian(PV_POINT, 2),
        "tariff": TARIFF,
        "start": BACKTEST_START.isoformat(),
        "days": DAYS,
        "batteries": [{"name": "BESS 1", "power_kw": 300, "energy_kwh": 600}],
    }
    return request | changes


def test_a_backtest_replays_every_policy() -> None:
    response = make_api().call("POST", "/api/scheduling/backtest", backtest_request(), "token")
    assert response.status_code == 200, response.text
    result = BacktestResponse.model_validate(response.json())

    slots = DAYS * 96
    assert result.start == BACKTEST_START and result.slot_count == slots
    assert result.tariff_name == "Flat" and result.timezone
    assert len(result.load_kw) == len(result.pv_kw) == slots
    assert max(result.load_kw) == 600 and max(result.pv_kw) == 100
    names = [run.name for run in result.runs]
    assert names == [
        "no_battery",
        "rule_based",
        "lp_persistence",
        "lp_perfect_forecast",
        "perfect_hindsight",
    ]
    no_battery, _, optimizer, _, hindsight = result.runs
    assert no_battery.peak_import_kw == 600 and no_battery.bill_savings == 0
    # Every day looks the same, so yesterday is a perfect forecast: the optimizer shaves the
    # evening peak (demand charge) like hindsight does.
    assert optimizer.peak_import_kw < 600 and optimizer.bill_savings > 0
    assert hindsight.bill_savings >= optimizer.bill_savings - 0.01
    assert result.capture_pct is not None and result.capture_pct > 90
    for run in result.runs:
        assert len(run.grid_kw) == len(run.battery_kw) == len(run.soc_pct) == slots
    assert all(0 <= soc <= 100 for soc in optimizer.soc_pct)


def test_refuses_an_unknown_tariff_version_and_a_bad_start() -> None:
    api = make_api()
    unknown = backtest_request(tariff={"tariff_id": 1, "version": 9})
    assert api.call("POST", "/api/scheduling/backtest", unknown, "token").status_code == 422
    off_slot = backtest_request(start=(BACKTEST_START + timedelta(minutes=7)).isoformat())
    assert api.call("POST", "/api/scheduling/backtest", off_slot, "token").status_code == 422


def test_refuses_dates_outside_the_data() -> None:
    samples = [
        {"time": (START + timedelta(minutes=15 * index)).isoformat(), "kw": 100.0}
        for index in range(96)
    ]
    request = backtest_request(load={"kind": "manual", "samples": samples}, pv=None)
    response = make_api().call("POST", "/api/scheduling/backtest", request, "token")
    assert response.status_code == 422
    assert "doesn't cover" in response.json()["detail"]
