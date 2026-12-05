"""Run modes: run presets (one click sets a random SOC per BESS within the preset's range, its
round-trip efficiency and auto dispatch; any change by hand, activate or reset returns to manual)
and random events (a few event scenarios per sim day at seeded random steps, a still-running one
skipped, a fresh plan every sim day), in the engine and over HTTP."""

import asyncio
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import pytest
from conftest import PROFILES, site_config_dict
from fastapi.testclient import TestClient

from powerflow.app import create_app
from powerflow.conditions import BreakerChange
from powerflow.conditions.scenario import EventScenario, ScenarioEvent, StepTrigger
from powerflow.core.auto_dispatch import AutoDispatchBessSettings, AutoDispatchRequest, resolve
from powerflow.core.battery import BessBatteryRequest
from powerflow.core.engine import Engine
from powerflow.core.random_events import plan_day, steps_per_day
from powerflow.core.run_presets import BUILTIN_RUN_PRESETS, RunPreset, Span
from powerflow.core.runtime import SiteRuntime
from powerflow.errors import AutoDispatchError, ConditionError
from powerflow.models.bess import BessParams
from powerflow.network.pandapower_solver import PandapowerSolver
from powerflow.site_config import SiteConfig
from powerflow.storage import InMemoryConfigRepository
from powerflow.storage.seed_data import default_sites

HOUR_S = 3600.0
PRESET = BUILTIN_RUN_PRESETS[0]


def make_engine(n_bess: int = 2, step_s: float = 1.0) -> Engine:
    config_dict = site_config_dict(n_bess=n_bess)
    config_dict["simulation"]["step_s"] = step_s
    for bess in config_dict["bess"]:
        bess["battery"].update({"soc_min_pct": 10, "soc_max_pct": 90})
    config = SiteConfig.model_validate(config_dict)
    return Engine(SiteRuntime.build(config, PROFILES, PandapowerSolver), PandapowerSolver, PROFILES)


def open_breaker(name: str = "bess1") -> EventScenario:
    return EventScenario(
        events=[
            ScenarioEvent(at=StepTrigger(step=1), change=BreakerChange(breaker=name, closed=False))
        ]
    )


def long_scenario() -> EventScenario:
    """Still playing 10 steps after it starts."""
    return EventScenario(
        events=[
            ScenarioEvent(
                at=StepTrigger(step=1), change=BreakerChange(breaker="pv1", closed=False)
            ),
            ScenarioEvent(
                at=StepTrigger(step=10), change=BreakerChange(breaker="pv1", closed=True)
            ),
        ]
    )


class TestPlanDay:
    def test_distinct_steps_in_the_day_in_order(self) -> None:
        plan = plan_day(["a", "b"], 5, first_step=100, day_steps=24, seed=3, day=0)
        steps = [start.step for start in plan]
        assert len(plan) == 5 and steps == sorted(set(steps))
        assert all(100 <= step < 124 for step in steps)
        assert {start.scenario for start in plan} <= {"a", "b"}

    def test_seeded_by_seed_and_day(self) -> None:
        first = plan_day(["a", "b", "c"], 4, 1, 1000, seed=3, day=0)
        assert plan_day(["a", "b", "c"], 4, 1, 1000, seed=3, day=0) == first
        assert plan_day(["a", "b", "c"], 4, 1, 1000, seed=3, day=1) != first
        assert plan_day(["a", "b", "c"], 4, 1, 1000, seed=4, day=0) != first

    def test_never_more_events_than_steps_and_none_without_scenarios(self) -> None:
        assert len(plan_day(["a"], 10, 1, day_steps=3, seed=0, day=0)) == 3
        assert plan_day([], 3, 1, 100, seed=0, day=0) == []

    def test_a_day_of_steps(self) -> None:
        assert steps_per_day(1.0) == 86_400 and steps_per_day(HOUR_S) == 24


def extremes(preset: RunPreset) -> list[RunPreset]:
    """The preset with every range pinned to its low end, and to its high end."""
    spans = {name: value for name, value in preset if isinstance(value, Span)}
    return [
        preset.model_copy(
            update={
                name: Span(min=getattr(span, end), max=getattr(span, end))
                for name, span in spans.items()
            }
        )
        for end in ("min", "max")
    ]


class TestPresetModels:
    def test_a_span_is_ordered(self) -> None:
        with pytest.raises(ValueError):
            Span(min=60, max=40)

    def test_the_window_edges_cannot_cross(self) -> None:
        with pytest.raises(ValueError):
            PRESET.model_validate(PRESET.model_dump() | {"soc_low_pct": {"min": 20, "max": 70}})

    def test_names_are_unique(self) -> None:
        names = [preset.name for preset in BUILTIN_RUN_PRESETS]
        assert len(names) == len(set(names)) and len(names) >= 2

    @pytest.mark.parametrize("site", sorted(default_sites()))
    def test_every_draw_of_every_preset_fits_every_default_site(self, site: str) -> None:
        rng = np.random.default_rng(0)
        for bess in default_sites()[site].bess:
            params = BessParams.from_config(bess)
            for preset in BUILTIN_RUN_PRESETS:
                for pinned in extremes(preset):
                    draw = pinned.draw(rng)
                    assert resolve(
                        bess.id, params, AutoDispatchBessSettings(), draw.auto_dispatch, 50
                    )


BESS_IDS = ("bess1", "bess2")


class TestEnginePresets:
    def test_each_bess_gets_its_own_values_within_the_ranges(self) -> None:
        engine = make_engine()
        status = engine.apply_run_preset(PRESET)
        assert status.name == PRESET.name == engine.run_preset_status().name
        report = engine.auto_dispatch_status()
        assert report.enabled and report.defaults == AutoDispatchBessSettings()
        overrides = [report.bess_overrides[asset_id] for asset_id in BESS_IDS]
        assert overrides[0] != overrides[1]
        for settings in overrides:
            assert (
                PRESET.discharge_pct.min
                <= (settings.discharge_pct or 0)
                <= PRESET.discharge_pct.max
            )
            assert PRESET.soc_low_pct.min <= (settings.soc_low_pct or 0) <= PRESET.soc_low_pct.max
            assert (
                PRESET.p_noise_std_pct.min
                <= (settings.p_noise_std_pct or 0)
                <= PRESET.p_noise_std_pct.max
            )
            assert settings.start_direction is not None
        batteries = [engine.battery(asset_id) for asset_id in BESS_IDS]
        assert batteries[0].soc_pct != batteries[1].soc_pct
        for battery in batteries:
            assert PRESET.initial_soc_pct.min <= battery.soc_pct <= PRESET.initial_soc_pct.max
            efficiency = battery.round_trip_efficiency_pct or 0
            assert (
                PRESET.round_trip_efficiency_pct.min
                <= efficiency
                <= PRESET.round_trip_efficiency_pct.max
            )

    def test_reproducible_but_fresh_on_each_apply(self) -> None:
        first, second = make_engine(), make_engine()
        first.apply_run_preset(PRESET)
        second.apply_run_preset(PRESET)
        assert (
            first.auto_dispatch_status().bess_overrides
            == second.auto_dispatch_status().bess_overrides
        )
        before = first.auto_dispatch_status().bess_overrides
        first.apply_run_preset(PRESET)
        assert first.auto_dispatch_status().bess_overrides != before

    def test_a_change_by_hand_returns_to_manual(self) -> None:
        engine = make_engine()
        engine.apply_run_preset(PRESET)
        engine.set_battery("bess1", BessBatteryRequest(soc_pct=50))
        assert engine.run_preset_status().name is None
        engine.apply_run_preset(PRESET)
        engine.set_auto_dispatch(AutoDispatchRequest(enabled=False))
        assert engine.run_preset_status().name is None

    def test_manual_leaves_the_run_as_it_is(self) -> None:
        engine = make_engine()
        engine.apply_run_preset(PRESET)
        assert engine.clear_run_preset().name is None
        assert engine.auto_dispatch_status().enabled

    def test_reset_returns_to_manual(self) -> None:
        engine = make_engine()
        engine.apply_run_preset(PRESET)
        asyncio.run(engine.reset())
        assert engine.run_preset_status().name is None
        assert not engine.auto_dispatch_status().enabled

    def test_a_window_outside_a_battery_changes_nothing(self) -> None:
        engine = make_engine()
        soc_before = engine.battery("bess1").soc_pct
        unfit = PRESET.model_copy(update={"soc_low_pct": Span(min=2, max=3)})
        with pytest.raises(AutoDispatchError):
            engine.apply_run_preset(unfit)
        assert engine.battery("bess1").soc_pct == soc_before
        assert not engine.auto_dispatch_status().enabled
        assert engine.run_preset_status().name is None


class TestEngineRandomEvents:
    def test_starts_the_planned_scenarios_through_the_day(self) -> None:
        engine = make_engine(step_s=HOUR_S)
        report = engine.set_random_events(3, {"open": open_breaker()})
        assert report.enabled and report.events_per_day == 3 and report.scenarios == ["open"]
        planned = [event.step for event in report.upcoming]
        assert len(planned) == 3 and all(1 <= step <= 24 for step in planned)
        first = planned[0]
        asyncio.run(engine.step(first))
        conditions = engine.active_conditions()
        assert [run.name for run in conditions.scenarios] == ["open"]
        assert not next(item for item in conditions.breakers if item.id == "bess1").closed
        asyncio.run(engine.step(24 - first))
        status = engine.random_events_status()
        assert status.started == 3 and status.skipped == 0
        assert [event.step for event in status.upcoming] != planned

    def test_plans_a_new_day_after_each_day(self) -> None:
        engine = make_engine(step_s=HOUR_S)
        engine.set_random_events(2, {"open": open_breaker()})
        asyncio.run(engine.step(24))
        upcoming = engine.random_events_status().upcoming
        assert len(upcoming) == 2 and all(25 <= event.step <= 48 for event in upcoming)
        asyncio.run(engine.step(24))
        assert engine.random_events_status().started == 4

    def test_a_scenario_still_running_is_skipped(self) -> None:
        engine = make_engine(step_s=HOUR_S)
        engine.set_random_events(24, {"long": long_scenario()})
        asyncio.run(engine.step(24))
        status = engine.random_events_status()
        assert status.started + status.skipped == 24 and status.skipped > 0

    def test_off_and_reset_stop_it(self) -> None:
        engine = make_engine(step_s=HOUR_S)
        engine.set_random_events(3, {"open": open_breaker()})
        assert not engine.set_random_events(None, {}).enabled
        engine.set_random_events(3, {"open": open_breaker()})
        asyncio.run(engine.reset())
        assert not engine.random_events_status().enabled

    def test_needs_a_scenario(self) -> None:
        with pytest.raises(ConditionError):
            make_engine().set_random_events(3, {})


SITE = "2bess_1pv"
EMPTY_SITE = "test_site"


@pytest.fixture
def client(profiles_copy: Path) -> Iterator[TestClient]:
    repository = InMemoryConfigRepository.with_default_sites()

    async def fill() -> None:
        await repository.put_site(EMPTY_SITE, SiteConfig.model_validate(site_config_dict()))
        await repository.set_active_site(SITE)

    asyncio.run(fill())
    with TestClient(create_app(profiles_copy, repository)) as test_client:
        yield test_client


class TestApi:
    def test_presets_apply_and_manual(self, client: TestClient) -> None:
        listed = [
            RunPreset.model_validate(item) for item in client.get("/api/sim/run-presets").json()
        ]
        assert listed == list(BUILTIN_RUN_PRESETS)
        assert client.get("/api/sim/run-preset").json() == {"name": None}
        applied = client.put("/api/sim/run-preset", json={"name": PRESET.name})
        assert applied.status_code == 200, applied.text
        assert applied.json() == {"name": PRESET.name}
        assert client.get("/api/sim/auto-dispatch").json()["enabled"] is True
        assert client.put("/api/sim/run-preset", json={"name": None}).json() == {"name": None}
        assert client.get("/api/sim/auto-dispatch").json()["enabled"] is True
        assert client.put("/api/sim/run-preset", json={"name": "nope"}).status_code == 404

    def test_random_events_draw_from_the_sites_scenarios(self, client: TestClient) -> None:
        stored = [item["name"] for item in client.get(f"/api/sites/{SITE}/event-scenarios").json()]
        on = client.put("/api/sim/random-events", json={"enabled": True, "events_per_day": 4})
        assert on.status_code == 200, on.text
        report = on.json()
        assert report["enabled"] and report["scenarios"] == stored and len(report["upcoming"]) == 4
        assert client.get("/api/sim/random-events").json() == report
        named = client.put(
            "/api/sim/random-events", json={"enabled": True, "scenarios": stored[:1]}
        ).json()
        assert named["scenarios"] == stored[:1] and named["events_per_day"] == 3
        off = client.put("/api/sim/random-events", json={"enabled": False}).json()
        assert off["enabled"] is False and off["upcoming"] == []

    def test_random_events_errors(self, client: TestClient) -> None:
        unknown = {"enabled": True, "scenarios": ["nope"]}
        assert client.put("/api/sim/random-events", json=unknown).status_code == 404
        too_many = {"enabled": True, "events_per_day": 25}
        assert client.put("/api/sim/random-events", json=too_many).status_code == 422
        assert client.post("/api/sim/stop").status_code == 200
        assert client.post(f"/api/sites/{EMPTY_SITE}/activate").status_code == 200
        none_to_draw = client.put("/api/sim/random-events", json={"enabled": True})
        assert none_to_draw.status_code == 422
