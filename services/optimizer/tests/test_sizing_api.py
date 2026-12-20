"""The sizing API end to end, in process, with an in-memory store and a fake historian."""

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest

from optimizer.app import create_app
from optimizer.fake_data.fake_historian import FakeHistorian
from optimizer.fake_data.in_memory_study_store import InMemoryStudyStore
from optimizer.fake_data.in_memory_tariff_store import InMemoryTariffStore
from optimizer.fake_data.tariffs import flat_tariff
from optimizer.scheduling.service import SchedulingService
from optimizer.schemas.sizing import Checklist, ProfilePreview, Study, StudySummary
from optimizer.sizing.service import SizingService
from optimizer.tariffs.service import TariffService
from optimizer.wiring import Services

START = datetime(2026, 3, 1, tzinfo=UTC)
LOAD_POINT, PV_POINT = 11, 12

# The first tariff each Api creates (see Api.__init__).
TARIFF = {"tariff_id": 1, "version": 1}
BATTERY = {"energy_cost_per_kwh": 250, "power_cost_per_kw": 150}
FINANCE = {"lifetime_years": 15, "discount_rate_pct": 7}


def site_reading(point_id: int, moment: datetime) -> float | None:
    """Load: 300 kW, 600 kW from 17:00 to 19:00 every day. PV: 100 kW from 10:00 to 15:00."""
    if point_id == LOAD_POINT:
        return 600.0 if 17 <= moment.hour < 19 else 300.0
    if point_id == PV_POINT:
        return 100.0 if 10 <= moment.hour < 15 else 0.0
    return None


class Api:
    def __init__(self, historian: FakeHistorian) -> None:
        self.historian = historian
        studies, tariffs = InMemoryStudyStore(), InMemoryTariffStore()
        sizing = SizingService(studies, historian, tariffs)
        self.app = create_app(
            Services(
                sizing=sizing,
                tariffs=TariffService(tariffs, studies),
                scheduling=SchedulingService(sizing, tariffs),
            )
        )
        body = flat_tariff(demand_per_kw_month=15, energy_per_kwh=0.12).model_dump(mode="json")
        created = self.call("POST", "/api/tariffs", {"name": "Flat", "body": body})
        assert created.status_code == 201, created.text

    def call(
        self, method: str, path: str, json: Any = None, token: str | None = None
    ) -> httpx.Response:
        headers = {"Authorization": f"Bearer {token}"} if token else {}

        async def send() -> httpx.Response:
            transport = httpx.ASGITransport(app=self.app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                return await client.request(method, path, json=json, headers=headers)

        return asyncio.run(send())


def historian_inputs(days: int = 31) -> dict[str, Any]:
    return {
        "load": {
            "kind": "historian",
            "site_id": 7,
            "components": [
                {"device_id": 1, "point_id": LOAD_POINT, "label": "Site load"},
                {"device_id": 2, "point_id": PV_POINT, "label": "PV", "sign": -1},
            ],
            "start": START.isoformat(),
            "end": (START + timedelta(days=days)).isoformat(),
        },
        "tariff": TARIFF,
        "battery": BATTERY,
        "finance": FINANCE,
    }


def make_api(
    value_at: Callable[[int, datetime], float | None] = site_reading, **kwargs: Any
) -> Api:
    return Api(FakeHistorian(value_at, **kwargs))


def test_healthz() -> None:
    assert make_api().call("GET", "/api/healthz").json() == {"ok": True}


def test_create_list_replace_delete() -> None:
    api = make_api()
    created = api.call("POST", "/api/sizing/studies", {"name": "Draft"})
    assert created.status_code == 201
    study = Study.model_validate(created.json())
    assert study.inputs.load is None and study.result is None

    listed = [
        StudySummary.model_validate(item) for item in api.call("GET", "/api/sizing/studies").json()
    ]
    assert [item.name for item in listed] == ["Draft"]

    replaced = api.call(
        "PUT", f"/api/sizing/studies/{study.id}", {"name": "Site 7", "inputs": historian_inputs()}
    )
    assert replaced.status_code == 200
    assert Study.model_validate(replaced.json()).site_id == 7

    assert api.call("DELETE", f"/api/sizing/studies/{study.id}").status_code == 204
    assert api.call("GET", f"/api/sizing/studies/{study.id}").status_code == 404


def test_unknown_fields_are_refused() -> None:
    response = make_api().call(
        "POST", "/api/sizing/studies", {"name": "x", "inputs": {"tarif": {}}}
    )
    assert response.status_code == 422


def test_checklist_and_a_run_that_is_not_ready() -> None:
    api = make_api()
    study_id = api.call("POST", "/api/sizing/studies", {"name": "Draft"}).json()["id"]
    checklist = Checklist.model_validate(
        api.call("GET", f"/api/sizing/studies/{study_id}/checklist").json()
    )
    assert checklist.ready is False
    run = api.call("POST", f"/api/sizing/studies/{study_id}/run")
    assert run.status_code == 422
    assert "Load profile" in run.json()["detail"]


def test_a_historian_run_sizes_and_forwards_the_token() -> None:
    api = make_api(required_token="user-token", timezone="America/Los_Angeles")
    body = {"name": "Site 7", "inputs": historian_inputs()}
    study_id = api.call("POST", "/api/sizing/studies", body).json()["id"]

    response = api.call("POST", f"/api/sizing/studies/{study_id}/run", token="user-token")
    assert response.status_code == 200, response.text
    result = Study.model_validate(response.json()).result
    assert result is not None
    assert result.timezone == "America/Los_Angeles"
    assert result.candidates_suggested is True
    assert result.data_quality.peak_kw == 600  # PV is off at the evening peak
    assert result.data_quality.missing_slots == 0
    assert len(result.candidates) == 12
    assert result.best_npv_index == result.featured_index
    best = result.candidates[result.featured_index]
    assert best.npv == max(candidate.npv or 0.0 for candidate in result.candidates)
    assert result.featured_day is not None
    assert max(result.featured_day.shaved_kw) < 600
    assert set(api.historian.tokens) == {"user-token"}

    stored = Study.model_validate(api.call("GET", f"/api/sizing/studies/{study_id}").json())
    assert stored.result == result


def test_the_preview_shows_what_a_run_would_size_against() -> None:
    api = make_api(required_token="user-token")
    inputs = historian_inputs(days=14)
    load = {**inputs["load"], "components": [inputs["load"]["components"][0]]}
    pv = {**load, "components": [{"device_id": 2, "point_id": PV_POINT, "label": "PV"}]}
    body = {"timezone": "UTC", "load": load, "pv": pv}
    response = api.call("POST", "/api/sizing/preview", body, token="user-token")
    assert response.status_code == 200, response.text
    preview = ProfilePreview.model_validate(response.json())
    assert preview.days == 14
    assert preview.load_peak_kw == 600
    assert preview.load_kwh == pytest.approx(14 * (300 * 22 + 600 * 2))
    assert preview.pv_kwh == pytest.approx(14 * 100 * 5)
    assert [month.month for month in preview.months] == ["2026-03"]
    # March only: the all-data average days, no season.
    weekday = preview.typical_days[0]
    assert weekday.label == "All data, weekday" and weekday.days == 10
    assert weekday.load_kw[18] == 600 and weekday.load_kw[3] == 300
    assert weekday.pv_kw is not None and weekday.pv_kw[12] == 100
    assert [day.label for day in preview.typical_days] == ["All data, weekday", "All data, weekend"]
    assert len(preview.peak_day.load_kw) == 96
    assert set(api.historian.tokens) == {"user-token"}


def test_the_preview_of_typical_profiles_has_seasons_and_notes() -> None:
    body = {
        "timezone": "America/Chicago",
        "load": {
            "kind": "typical",
            "load_type": "office",
            "min_kw": 50,
            "max_kw": 300,
            "year": 2025,
        },
        "pv": {"kind": "typical", "capacity_kwp": 200, "latitude": 41.9, "longitude": -87.6},
    }
    response = make_api().call("POST", "/api/sizing/preview", body)
    assert response.status_code == 200, response.text
    preview = ProfilePreview.model_validate(response.json())
    assert preview.load_peak_kw == pytest.approx(300)
    assert len(preview.months) == 12
    assert [day.label for day in preview.typical_days] == [
        "All data, weekday",
        "All data, weekend",
        "Summer (Jun-Aug) weekday",
        "Summer (Jun-Aug) weekend",
        "Winter (Dec-Feb) weekday",
        "Winter (Dec-Feb) weekend",
    ]
    summer, winter = preview.typical_days[2].pv_kw, preview.typical_days[4].pv_kw
    assert summer is not None and winter is not None and max(summer) > max(winter)
    assert preview.notes[0].startswith("The load is estimated")


def test_a_refused_historian_read_is_403() -> None:
    api = make_api(required_token="user-token")
    study_id = api.call(
        "POST", "/api/sizing/studies", {"name": "x", "inputs": historian_inputs()}
    ).json()["id"]
    response = api.call("POST", f"/api/sizing/studies/{study_id}/run", token="someone-else")
    assert response.status_code == 403


def test_a_point_that_is_not_power_is_422() -> None:
    api = make_api(unit="kWh")
    study_id = api.call(
        "POST", "/api/sizing/studies", {"name": "x", "inputs": historian_inputs()}
    ).json()["id"]
    response = api.call("POST", f"/api/sizing/studies/{study_id}/run")
    assert response.status_code == 422
    assert "not a power unit" in response.json()["detail"]


def test_a_manual_profile_with_chosen_sizes() -> None:
    samples: list[dict[str, Any]] = []
    moment = START
    while moment < START + timedelta(days=14):
        samples.append({"time": moment.isoformat(), "kw": 400.0 if moment.hour == 18 else 200.0})
        moment += timedelta(minutes=15)
    inputs = {
        "load": {"kind": "manual", "samples": samples},
        "tariff": TARIFF,
        "battery": BATTERY,
        "finance": FINANCE,
        "candidates": {"power_kw": [100, 200], "energy_kwh": [200, 400]},
    }
    api = make_api()
    study_id = api.call("POST", "/api/sizing/studies", {"name": "CSV", "inputs": inputs}).json()[
        "id"
    ]
    response = api.call("POST", f"/api/sizing/studies/{study_id}/run")
    assert response.status_code == 200, response.text
    result = Study.model_validate(response.json()).result
    assert result is not None
    assert result.timezone == "UTC"
    assert result.candidates_suggested is False
    assert [(c.power_kw, c.energy_kwh) for c in result.candidates] == [
        (100, 200),
        (100, 400),
        (200, 200),
        (200, 400),
    ]
    assert any("extrapolated" in warning for warning in result.data_quality.warnings)


def test_a_study_naming_a_missing_tariff_version_is_422() -> None:
    inputs = historian_inputs() | {"tariff": {"tariff_id": 1, "version": 9}}
    response = make_api().call("POST", "/api/sizing/studies", {"name": "x", "inputs": inputs})
    assert response.status_code == 422
    assert "no version 9" in response.json()["detail"]


def test_a_tariff_a_study_uses_cannot_be_deleted() -> None:
    api = make_api()
    api.call("POST", "/api/sizing/studies", {"name": "x", "inputs": historian_inputs()})
    response = api.call("DELETE", "/api/tariffs/1")
    assert response.status_code == 409


def test_a_result_names_its_tariff_and_bill() -> None:
    api = make_api()
    body = {"name": "Site 7", "inputs": historian_inputs()}
    study_id = api.call("POST", "/api/sizing/studies", body).json()["id"]
    result = Study.model_validate(
        api.call("POST", f"/api/sizing/studies/{study_id}/run").json()
    ).result
    assert result is not None
    assert result.tariff is not None
    assert (result.tariff.tariff_id, result.tariff.version, result.tariff.name) == (1, 1, "Flat")
    best = result.candidates[result.featured_index]
    assert best.annual_bill_after is not None and result.annual_bill_before is not None
    assert best.annual_bill_after < result.annual_bill_before
    assert result.annual_fixed_charges == 0


def test_a_typical_profile_runs_a_full_estimated_year() -> None:
    inputs = {
        "timezone": "America/Chicago",
        "load": {
            "kind": "typical",
            "load_type": "factory_2_shift",
            "min_kw": 100,
            "max_kw": 800,
            "year": 2025,
        },
        "tariff": TARIFF,
        "battery": BATTERY,
        "finance": FINANCE,
        "candidates": {"power_kw": [100], "energy_kwh": [200]},
    }
    api = make_api()
    created = api.call("POST", "/api/sizing/studies", {"name": "Typical", "inputs": inputs})
    assert created.status_code == 201, created.text
    study_id = created.json()["id"]

    checklist = Checklist.model_validate(
        api.call("GET", f"/api/sizing/studies/{study_id}/checklist").json()
    )
    load_item = next(item for item in checklist.items if item.key == "load")
    assert checklist.ready
    assert load_item.status == "ok"
    assert "Estimated" in load_item.detail

    response = api.call("POST", f"/api/sizing/studies/{study_id}/run")
    assert response.status_code == 200, response.text
    result = Study.model_validate(response.json()).result
    assert result is not None
    assert result.timezone == "America/Chicago"
    assert result.data_quality.peak_kw == 800
    assert len(result.featured_months) == 12
    assert result.notes[0].startswith("The load is estimated")


def test_a_typical_profile_needs_max_above_min() -> None:
    inputs = {
        "load": {"kind": "typical", "load_type": "office", "min_kw": 50, "max_kw": 50, "year": 2025}
    }
    response = make_api().call("POST", "/api/sizing/studies", {"name": "Bad", "inputs": inputs})
    assert response.status_code == 422


def test_pv_and_grid_limits_recommend_the_smallest_size_that_meets_them() -> None:
    """Load 300 kW (600 kW 17:00-19:00), PV 100 kW 10:00-15:00 from the historian points; import
    limit 450 kW: 150 kW for 2 h a day over it, no tariff or costs."""
    load = historian_inputs(days=14)["load"]
    pv = {**load, "components": [{"device_id": 2, "point_id": PV_POINT, "label": "PV"}]}
    load = {**load, "components": [load["components"][0]]}
    inputs = {
        "load": load,
        "pv": pv,
        "grid": {"import_limit_kw": 450},
        "candidates": {"power_kw": [100, 150, 200], "energy_kwh": [200, 350, 600]},
    }
    api = make_api()
    created = api.call("POST", "/api/sizing/studies", {"name": "Limits", "inputs": inputs})
    assert created.status_code == 201, created.text
    response = api.call("POST", f"/api/sizing/studies/{created.json()['id']}/run")
    assert response.status_code == 200, response.text
    result = Study.model_validate(response.json()).result
    assert result is not None
    assert result.tariff is None and result.annual_bill_before is None
    assert result.baseline.meets_limits is False
    assert result.baseline.import_over_limit_hours == pytest.approx(2 * 365.25)
    assert result.baseline.pv_kwh == pytest.approx(100 * 5 * 365.25)
    recommended = result.candidates[result.recommended_index or 0]
    assert result.recommended_index is not None
    # 150 kW for 2 h = 300 kWh a day; 350 kWh at 10-95% (88% efficiency) isn't enough.
    assert (recommended.power_kw, recommended.energy_kwh) == (150, 600)
    assert recommended.outcome.meets_limits is True
    assert recommended.capex is None and recommended.npv is None
    too_small = next(c for c in result.candidates if (c.power_kw, c.energy_kwh) == (100, 600))
    assert too_small.outcome.meets_limits is False

    # The procedure: 150 kW over the limit for 2 h (300 kWh) every day, with entered sizes.
    need = result.need
    assert need is not None
    assert need.import_over_kw == pytest.approx(150)
    assert need.import_over_days == 14
    assert need.import_worst_day_kwh == pytest.approx(300)
    assert need.pv_over_kw is None
    assert need.power_kw == pytest.approx(150)
    assert need.energy_kwh == pytest.approx(300 / 0.88**0.5 / 0.85)
    assert result.candidate_basis.source == "entered"
    assert result.recommended_by == "size"

    # Why each size passed or failed.
    weak = too_small.verdict
    assert weak is not None and weak.import_shortfall is not None
    assert weak.import_shortfall.worst_cause == "power"
    assert weak.import_shortfall.worst_kw == pytest.approx(50)
    assert weak.import_shortfall.hours_power == pytest.approx(2 * 365.25)
    assert weak.import_shortfall.hours_energy == 0
    short = next(c for c in result.candidates if (c.power_kw, c.energy_kwh) == (150, 350))
    assert short.verdict is not None and short.verdict.import_shortfall is not None
    assert short.verdict.import_shortfall.worst_cause == "energy"
    assert short.verdict.import_shortfall.hours_power == 0
    passing = recommended.verdict
    assert passing is not None and passing.meets_limits
    assert passing.import_shortfall is None and passing.curtailment_shortfall is None
    # 150 kW for 2 h a day: all of its power, 300 of the ~478 kWh it can deliver.
    assert passing.hold_peak_kw == pytest.approx(150)
    assert passing.hold_day_kwh == pytest.approx(300)
    assert passing.deliverable_kwh == pytest.approx(600 * 0.85 * 0.88**0.5)
    assert result.featured_day is not None and result.featured_day.pv_kw is not None
    assert any("No tariff" in note for note in result.notes)


def test_suggested_sizes_come_from_the_limit() -> None:
    inputs = {"load": historian_inputs(days=14)["load"], "grid": {"import_limit_kw": 400}}
    api = make_api()
    study_id = api.call("POST", "/api/sizing/studies", {"name": "S", "inputs": inputs}).json()["id"]
    result = Study.model_validate(
        api.call("POST", f"/api/sizing/studies/{study_id}/run").json()
    ).result
    assert result is not None and result.candidates_suggested
    assert result.candidate_basis.source == "limits"
    assert result.candidate_basis.power_factors == [0.5, 0.75, 1.0, 1.5]
    assert result.need is not None and result.need.power_kw == pytest.approx(200)
    # 600 kW from 17:00 to 19:00 (no PV then): 200 kW over the limit; half of it is tried too.
    assert min(candidate.power_kw for candidate in result.candidates) == 100
    assert any(candidate.outcome.meets_limits is False for candidate in result.candidates)
    assert result.recommended_index is not None


def test_typical_pv_is_estimated_for_the_load_dates() -> None:
    inputs = {
        "timezone": "America/Los_Angeles",
        "load": {
            "kind": "typical",
            "load_type": "warehouse",
            "min_kw": 100,
            "max_kw": 400,
            "year": 2025,
        },
        "pv": {"kind": "typical", "capacity_kwp": 300, "latitude": 37.4, "longitude": -122.0},
        "grid": {"import_limit_kw": 350, "export_limit_kw": 50},
    }
    api = make_api()
    created = api.call("POST", "/api/sizing/studies", {"name": "PV", "inputs": inputs})
    assert created.status_code == 201, created.text
    study_id = created.json()["id"]

    checklist = Checklist.model_validate(
        api.call("GET", f"/api/sizing/studies/{study_id}/checklist").json()
    )
    pv_item = next(item for item in checklist.items if item.key == "pv")
    assert pv_item.status == "ok" and pv_item.detail.startswith("Estimated: 300 kWp")

    response = api.call("POST", f"/api/sizing/studies/{study_id}/run")
    assert response.status_code == 200, response.text
    result = Study.model_validate(response.json()).result
    assert result is not None
    assert result.data_quality.pv_missing_pct == 0
    # About 1500 kWh per kWp a year on average weather in California.
    pv_kwh, curtailed_kwh = result.baseline.pv_kwh, result.baseline.pv_curtailed_kwh
    assert pv_kwh is not None and curtailed_kwh is not None
    assert 300 * 1300 < pv_kwh < 300 * 1800
    assert curtailed_kwh > 0
    assert any(note.startswith("The PV is estimated") for note in result.notes)


def test_a_typical_load_needs_a_time_zone_and_pv_must_fit_it() -> None:
    inputs: dict[str, Any] = {
        "load": {
            "kind": "typical",
            "load_type": "office",
            "min_kw": 50,
            "max_kw": 300,
            "year": 2025,
        },
        "pv": {"kind": "typical", "capacity_kwp": 100, "latitude": 37.4, "longitude": 122.0},
    }
    api = make_api()
    study_id = api.call("POST", "/api/sizing/studies", {"name": "TZ", "inputs": inputs}).json()[
        "id"
    ]
    checklist = Checklist.model_validate(
        api.call("GET", f"/api/sizing/studies/{study_id}/checklist").json()
    )
    load_item = next(item for item in checklist.items if item.key == "load")
    assert not checklist.ready and load_item.status == "missing"
    assert "time zone" in load_item.detail
    assert api.call("POST", f"/api/sizing/studies/{study_id}/run").status_code == 422

    inputs["timezone"] = "America/Los_Angeles"
    api.call("PUT", f"/api/sizing/studies/{study_id}", {"name": "TZ", "inputs": inputs})
    checklist = Checklist.model_validate(
        api.call("GET", f"/api/sizing/studies/{study_id}/checklist").json()
    )
    pv_item = next(item for item in checklist.items if item.key == "pv")
    assert checklist.ready and pv_item.status == "warning"
    assert "west is negative" in pv_item.detail


def test_typical_pv_needs_a_real_location() -> None:
    inputs = {
        "load": historian_inputs(days=14)["load"],
        "pv": {"kind": "typical", "capacity_kwp": 100, "latitude": 95, "longitude": 0},
    }
    response = make_api().call("POST", "/api/sizing/studies", {"name": "Bad", "inputs": inputs})
    assert response.status_code == 422


def test_pv_that_does_not_cover_the_load_is_422() -> None:
    load = historian_inputs(days=14)["load"]
    later = START + timedelta(days=100)
    pv = {
        "kind": "manual",
        "samples": [
            {"time": later.isoformat(), "kw": 10},
            {"time": (later + timedelta(hours=1)).isoformat(), "kw": 10},
        ],
    }
    api = make_api()
    body = {"name": "PV", "inputs": {"load": load, "pv": pv}}
    study_id = api.call("POST", "/api/sizing/studies", body).json()["id"]
    response = api.call("POST", f"/api/sizing/studies/{study_id}/run")
    assert response.status_code == 422
    assert "PV data" in response.text


def test_hourly_pv_is_interpolated_onto_the_load() -> None:
    load = historian_inputs(days=14)["load"]
    samples: list[dict[str, Any]] = []
    moment = START
    while moment < START + timedelta(days=14):
        samples.append({"time": moment.isoformat(), "kw": 50.0 if 10 <= moment.hour < 15 else 0.0})
        moment += timedelta(hours=1)
    api = make_api()
    body = {
        "name": "Hourly PV",
        "inputs": {"load": load, "pv": {"kind": "manual", "samples": samples}},
    }
    study_id = api.call("POST", "/api/sizing/studies", body).json()["id"]
    response = api.call("POST", f"/api/sizing/studies/{study_id}/run")
    assert response.status_code == 200, response.text
    result = Study.model_validate(response.json()).result
    assert result is not None
    # The last reading is at 23:00: the three slots after it are outside the data.
    assert result.data_quality.pv_missing_pct == pytest.approx(100 * 3 / (14 * 96))
    assert result.baseline.pv_kwh is not None and result.baseline.pv_kwh > 0
