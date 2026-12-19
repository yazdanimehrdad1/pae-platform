"""Editing sites: fixed Modbus slots, duplicating a site, checking an edit before saving it, the
starting values for a new asset, and a default site's shipped config (to reset it)."""

import asyncio
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from conftest import (
    DEFAULT_SITES,
    POINT_STANDARD,
    PROFILES,
    bess_entry,
    default_site,
    site_config_dict,
)
from fastapi.testclient import TestClient
from pydantic import ValidationError

from powerflow.app import create_app
from powerflow.core.asset_defaults import asset_defaults
from powerflow.point_standard import build_layout
from powerflow.point_standard.layout import modbus_layout
from powerflow.site_config import SiteConfig, bess_slots, with_modbus_slots
from powerflow.storage import InMemoryConfigRepository, ProfileFolder
from powerflow.storage.seed_data import default_site_configs, default_sites

TEST_SITE = "test_site"


def bases(config: SiteConfig) -> dict[str, int]:
    return {device.label: device.base for device in build_layout(config, POINT_STANDARD)}


def stored_form(config: SiteConfig) -> dict[str, Any]:
    """The config as a client sends it back (JSON, every field)."""
    return config.model_dump(mode="json")


def without_bess1(config: SiteConfig) -> dict[str, Any]:
    raw = stored_form(config)
    raw["bess"] = [item for item in raw["bess"] if item["id"] != "bess1"]
    raw["meters"] = [item for item in raw["meters"] if item["transformer"] != "bess1"]
    return raw


# -- the model ---------------------------------------------------------------------------------


class TestModbusSlots:
    def test_default_sites_get_their_list_positions(self) -> None:
        """The migration gives every asset its old position, so no address changes."""
        for config in DEFAULT_SITES.values():
            assert [item.modbus_slot for item in config.bess] == list(range(len(config.bess)))
            assert [item.modbus_slot for item in config.pv] == list(range(len(config.pv)))
            assert [item.modbus_slot for item in config.loads] == list(range(len(config.loads)))
            assert [item.modbus_slot for item in config.meters] == list(
                range(1, len(config.meters) + 1)
            )

    def test_removing_an_asset_moves_no_other_device(self) -> None:
        config = default_site("2bess_1pv")
        before = bases(config)
        after = bases(SiteConfig.model_validate(without_bess1(config)))
        assert "bess.bess1" not in after
        assert after["bess.bess2"] == before["bess.bess2"] == 1100
        assert after["feeder_meter.m_bess2"] == before["feeder_meter.m_bess2"]
        assert after["feeder_meter.m_pv1"] == before["feeder_meter.m_pv1"]

    def test_reordering_assets_moves_no_device(self) -> None:
        config = default_site("2bess_1pv")
        raw = stored_form(config)
        raw["bess"].reverse()
        assert bases(SiteConfig.model_validate(raw)) == bases(config)

    def test_a_new_asset_takes_the_lowest_free_slot(self) -> None:
        raw = without_bess1(default_site("2bess_1pv"))
        raw["bess"].append({**bess_entry("bess3"), "collector": "mv1"})
        raw["bess"][-1]["inverter"]["v_lv_kv"] = 0.69
        config = SiteConfig.model_validate(raw)
        assert bess_slots(config) == {"bess2": 1, "bess3": 0}
        assert bases(config)["bess.bess3"] == 1000
        stored = with_modbus_slots(config)
        assert [(item.id, item.modbus_slot) for item in stored.bess] == [("bess2", 1), ("bess3", 0)]

    def test_a_slot_used_twice_is_rejected(self) -> None:
        raw = site_config_dict(n_bess=2)
        raw["bess"][0]["modbus_slot"] = 3
        raw["bess"][1]["modbus_slot"] = 3
        with pytest.raises(ValidationError, match="modbus_slot used more than once"):
            SiteConfig.model_validate(raw)

    @pytest.mark.parametrize("slot", [-1, 10])
    def test_a_slot_outside_the_group_is_rejected(self, slot: int) -> None:
        raw = site_config_dict(n_bess=1)
        raw["bess"][0]["modbus_slot"] = slot
        with pytest.raises(ValidationError):
            SiteConfig.model_validate(raw)

    def test_a_feeder_meter_cant_take_the_poi_meters_slot(self) -> None:
        raw = stored_form(default_site("2bess_1pv"))
        raw["meters"][0]["modbus_slot"] = 0
        with pytest.raises(ValidationError):
            SiteConfig.model_validate(raw)

    def test_eleven_bess_dont_fit(self) -> None:
        with pytest.raises(ValidationError, match="don't fit the Modbus layout"):
            SiteConfig.model_validate(site_config_dict(n_bess=11))


# -- starting values for a new asset -------------------------------------------------------------


class TestAssetDefaults:
    def test_fit_the_site(self) -> None:
        config = default_site("2bess_1pv")
        defaults = asset_defaults(
            config,
            PROFILES.list_profiles(ProfileFolder.LOAD),
            PROFILES.list_profiles(ProfileFolder.PV),
            modbus_layout(),
        )
        assert defaults.bess is not None and defaults.pv is not None and defaults.load is not None
        assert (defaults.bess.id, defaults.bess.modbus_slot) == ("bess3", 2)
        assert (defaults.pv.id, defaults.pv.modbus_slot) == ("pv2", 1)
        assert (defaults.load.id, defaults.load.modbus_slot) == ("load2", 1)
        assert defaults.bess.transformer.vn_hv_kv == config.grid.vn_kv
        assert defaults.collector.id == "mv2"
        assert defaults.meter is None  # every BESS and PV transformer already has a meter

        # Each one can be added as it is.
        added = config.model_copy(
            update={
                "bess": [*config.bess, defaults.bess],
                "pv": [*config.pv, defaults.pv],
                "loads": [*config.loads, defaults.load],
                "collectors": [*config.collectors, defaults.collector],
            }
        )
        SiteConfig.model_validate(added.model_dump())

    def test_a_meter_for_an_unmetered_transformer(self) -> None:
        config = default_site("1bess_1pv")
        defaults = asset_defaults(config, ["typical"], ["clear_sky_high"], modbus_layout())
        assert defaults.meter is not None
        assert (defaults.meter.id, defaults.meter.transformer) == ("m_bess1", "bess1")
        assert defaults.meter.modbus_slot == 1

    def test_the_layout_is_where_modbus_serves_the_devices(self) -> None:
        """Every device's address is its group base + slot × registers per device."""
        layout = modbus_layout()
        groups = {"bess": layout.bess, "pv": layout.pv, "loads": layout.loads}
        for config in DEFAULT_SITES.values():
            served = bases(config)
            kinds = {"bess": "bess", "pv": "pv", "loads": "load"}
            for group, kind in kinds.items():
                for item in getattr(config, group):
                    expected = groups[group].base + item.modbus_slot * layout.registers_per_device
                    assert served[f"{kind}.{item.id}"] == expected
            for meter in config.meters:
                assert meter.modbus_slot is not None
                assert meter.modbus_slot >= layout.meters.first_slot
                expected = layout.meters.base + meter.modbus_slot * layout.registers_per_device
                assert served[f"feeder_meter.{meter.id}"] == expected

    def test_none_when_the_group_is_full(self) -> None:
        config = SiteConfig.model_validate(site_config_dict(n_bess=10))
        defaults = asset_defaults(config, ["typical"], ["clear_sky_high"], modbus_layout())
        assert defaults.bess is None and defaults.pv is not None


# -- default configs -----------------------------------------------------------------------------


def test_the_shipped_configs_are_what_a_fresh_database_holds() -> None:
    """0008's configs (what a default site resets to) = 0003's sites with 0007's slots."""
    assert default_site_configs() == default_sites()


# -- the API -----------------------------------------------------------------------------------


@pytest.fixture
def repository() -> InMemoryConfigRepository:
    repository = InMemoryConfigRepository.with_default_sites()

    async def fill() -> None:
        await repository.put_site(TEST_SITE, SiteConfig.model_validate(site_config_dict()))
        await repository.set_active_site(TEST_SITE)

    asyncio.run(fill())
    return repository


@pytest.fixture
def client(profiles_copy: Path, repository: InMemoryConfigRepository) -> Iterator[TestClient]:
    with TestClient(create_app(profiles_copy, repository)) as test_client:
        yield test_client


class TestSiteEditingApi:
    def test_put_stores_every_slot(self, client: TestClient) -> None:
        raw = site_config_dict(n_bess=2)
        assert "modbus_slot" not in raw["bess"][0]
        response = client.put("/api/sites/new_site", json=raw)
        assert response.status_code == 200, response.text
        stored = client.get("/api/sites/new_site").json()
        assert [item["modbus_slot"] for item in stored["bess"]] == [0, 1]
        assert [item["modbus_slot"] for item in stored["loads"]] == [0]

    def test_duplicate_copies_the_config_only(self, client: TestClient) -> None:
        response = client.post("/api/sites/2bess_1pv/duplicate", json={"name": "my_copy"})
        assert response.status_code == 201, response.text
        assert client.get("/api/sites/my_copy").json() == client.get("/api/sites/2bess_1pv").json()
        listed = {
            site["name"]: site["category"] for site in client.get("/api/sites").json()["sites"]
        }
        assert listed["my_copy"] == "custom"
        assert client.get("/api/sites/2bess_1pv/event-scenarios").json()  # the source has some
        assert client.get("/api/sites/my_copy/event-scenarios").json() == []

    def test_duplicate_wont_overwrite(self, client: TestClient) -> None:
        response = client.post("/api/sites/2bess_1pv/duplicate", json={"name": "1bess_1pv"})
        assert response.status_code == 409
        assert client.post("/api/sites/nope/duplicate", json={"name": "x"}).status_code == 404
        response = client.post("/api/sites/2bess_1pv/duplicate", json={"name": "Bad Name!"})
        assert response.status_code == 422

    def test_check_lists_the_scenarios_an_edit_makes_stale(self, client: TestClient) -> None:
        site = client.get("/api/sites/2bess_1pv").json()
        response = client.post(
            "/api/sites/2bess_1pv/check", json=without_bess1(SiteConfig.model_validate(site))
        )
        assert response.status_code == 200, response.text
        stale = {item["name"]: item for item in response.json()["stale_event_scenarios"]}
        assert "bess1-over-temperature-latched" in stale
        assert stale["bess1-over-temperature-latched"]["category"] == "default"
        assert stale["bess1-over-temperature-latched"]["problems"]
        assert not any(name.startswith("pv1-") for name in stale)
        # Checking saved nothing.
        assert client.get("/api/sites/2bess_1pv").json() == site

    def test_check_of_an_unchanged_or_new_site(self, client: TestClient) -> None:
        site = client.get("/api/sites/2bess_1pv").json()
        response = client.post("/api/sites/2bess_1pv/check", json=site)
        assert response.json() == {"stale_event_scenarios": []}
        response = client.post("/api/sites/brand_new/check", json=site_config_dict())
        assert response.json() == {"stale_event_scenarios": []}

    def test_check_refuses_what_save_would(self, client: TestClient) -> None:
        raw = site_config_dict()
        raw["loads"][0]["profile"]["scenario"] = "no_such_profile"
        assert client.post("/api/sites/2bess_1pv/check", json=raw).status_code == 422

    def test_a_stale_scenario_doesnt_block_the_save(self, client: TestClient) -> None:
        site = SiteConfig.model_validate(client.get("/api/sites/2bess_1pv").json())
        response = client.put("/api/sites/2bess_1pv", json=without_bess1(site))
        assert response.status_code == 200, response.text
        listed = {
            item["name"]: item["valid"]
            for item in client.get("/api/sites/2bess_1pv/event-scenarios").json()
        }
        assert listed["bess1-over-temperature-latched"] is False

    def test_a_default_site_resets_to_its_shipped_config(self, client: TestClient) -> None:
        shipped = client.get("/api/sites/2bess_1pv").json()
        edited = without_bess1(SiteConfig.model_validate(shipped))
        assert client.put("/api/sites/2bess_1pv", json=edited).status_code == 200
        response = client.get("/api/sites/2bess_1pv/default-config")
        assert response.status_code == 200, response.text
        assert response.json() == shipped
        # Saving it is the reset: the site and its built-in scenarios are back.
        assert client.put("/api/sites/2bess_1pv", json=response.json()).status_code == 200
        assert client.get("/api/sites/2bess_1pv").json() == shipped
        listed = client.get("/api/sites/2bess_1pv/event-scenarios").json()
        assert all(item["valid"] for item in listed)

    def test_only_default_sites_have_a_default_config(self, client: TestClient) -> None:
        assert (
            client.post("/api/sites/2bess_1pv/duplicate", json={"name": "copy"}).status_code == 201
        )
        assert client.get("/api/sites/copy/default-config").status_code == 404
        assert client.get(f"/api/sites/{TEST_SITE}/default-config").status_code == 404
        assert client.get("/api/sites/nope/default-config").status_code == 404

    def test_asset_defaults(self, client: TestClient) -> None:
        response = client.get("/api/sites/2bess_1pv/asset-defaults")
        assert response.status_code == 200, response.text
        defaults = response.json()
        assert defaults["bess"]["id"] == "bess3"
        assert defaults["bess"]["modbus_slot"] == 2
        assert defaults["line"]["length_km"] > 0
        assert defaults["modbus_layout"]["meters"] == {"base": 4000, "first_slot": 1, "slots": 10}
        assert client.get("/api/sites/nope/asset-defaults").status_code == 404
