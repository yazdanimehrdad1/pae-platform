"""Network builder + pandapower solver: hand calculation, power balance, scaling, divergence."""

import math

import pytest
from conftest import TRANSFORMER_2750, default_site, make_site_config, site_config_dict

from powerflow.errors import NonConvergenceError
from powerflow.network.energization import energize
from powerflow.network.pandapower_solver import PandapowerSolver
from powerflow.network.solver import GridState, Injection
from powerflow.network.topology import (
    GRID_IMPEDANCE,
    POI_LINE,
    InjectionKind,
    PoiBranchKind,
    bess_injection,
    build_topology,
    grid_impedance_ohm,
    load_injection,
    lv_bus,
    pv_injection,
    transformer_name,
)
from powerflow.site_config import SiteConfig


class TestTopology:
    def test_grid_impedance_from_short_circuit_power(self) -> None:
        r_ohm, x_ohm = grid_impedance_ohm(12.47, 100, 5)
        assert math.hypot(r_ohm, x_ohm) == pytest.approx(12.47**2 / 100)
        assert x_ohm / r_ohm == pytest.approx(5)

    def test_poi_branch_without_and_with_poi_line(self) -> None:
        plain = build_topology(make_site_config())
        assert (plain.poi_branch, plain.poi_branch_kind) == (
            GRID_IMPEDANCE,
            PoiBranchKind.IMPEDANCE,
        )
        reference = build_topology(default_site("2bess_1pv"))
        assert (reference.poi_branch, reference.poi_branch_kind) == (POI_LINE, PoiBranchKind.LINE)

    def test_each_asset_gets_lv_bus_transformer_and_injection(self) -> None:
        topology = build_topology(make_site_config(n_bess=2, n_pv=1))
        names = {injection.name: injection for injection in topology.injections}
        for asset in ("bess1", "bess2", "pv1"):
            assert topology.bus(lv_bus(asset)).vn_kv == 0.69
            assert any(tx.name == transformer_name(asset) for tx in topology.transformers)
        assert names[bess_injection("bess1")].kind is InjectionKind.GENERATOR
        assert names[pv_injection("pv1")].kind is InjectionKind.GENERATOR
        assert names[load_injection("load1")].kind is InjectionKind.LOAD


def single_transformer_site(sc_mva: float) -> SiteConfig:
    """Grid → POI → 2750 kVA, 5.75 %Z, X/R 7 transformer → load at 690 V. Nothing else."""
    return SiteConfig.model_validate(
        {
            "grid": {"vn_kv": 12.47, "sc_mva": sc_mva, "x_r": 5},
            "loads": [
                {
                    "id": "load1",
                    "bus": "poi",
                    "profile": {"scenario": "unused"},
                    "transformer": TRANSFORMER_2750,
                }
            ],
        }
    )


def test_hand_calculated_transformer_voltage_drop_and_losses() -> None:
    """Exact single-branch solution in per unit on the transformer base (2.75 MVA):
    V2 = V1 − Z·conj(S/V2), with Z = transformer + the grid equivalent in series."""
    sc_mva, s_base_mva = 100.0, 2.75
    p_kw, q_kvar = 2000.0, 500.0

    z_pct, x_r = 5.75, 7.0
    r_tx = z_pct / 100 / math.sqrt(1 + x_r**2)
    x_tx = math.sqrt((z_pct / 100) ** 2 - r_tx**2)
    z_tx = complex(r_tx, x_tx)
    r_grid = s_base_mva / sc_mva / math.sqrt(1 + 5**2)
    z_grid = complex(r_grid, r_grid * 5)

    load = complex(p_kw, q_kvar) / 1000 / s_base_mva
    v2 = complex(1, 0)
    for _ in range(100):
        v2 = 1 - (z_tx + z_grid) * (load / v2).conjugate()
    current = abs((load / v2).conjugate())
    expected_loss_kw = current**2 * z_tx.real * s_base_mva * 1000
    expected_q_loss_kvar = current**2 * z_tx.imag * s_base_mva * 1000

    topology = build_topology(single_transformer_site(sc_mva))
    result = PandapowerSolver(topology).solve({load_injection("load1"): Injection(p_kw, q_kvar)})

    assert result.buses[lv_bus("load1")].vm_pu == pytest.approx(abs(v2), rel=1e-6)
    transformer = result.transformers[transformer_name("load1")]
    assert transformer.p_loss_kw == pytest.approx(expected_loss_kw, rel=1e-4)
    assert transformer.q_loss_kvar == pytest.approx(expected_q_loss_kvar, rel=1e-4)
    # Sanity against the textbook estimate ΔV ≈ (R·P + X·Q) + (X·P − R·Q)²/2 (pu, assumes
    # |V2| ≈ 1, so it reads ~3 % low at this 2.8 % drop).
    drop = (z_tx + z_grid) * load.conjugate()
    assert 1 - abs(v2) == pytest.approx(drop.real + drop.imag**2 / 2, rel=0.05)
    # The POI imports the load plus the transformer losses.
    assert result.poi.p_kw == pytest.approx(-(p_kw + expected_loss_kw), rel=1e-5)
    # Transformer convention: flow toward the grid is positive, so a load draws negative P.
    assert transformer.p_lv_kw == pytest.approx(-p_kw, rel=1e-6)
    assert transformer.p_lv_kw - transformer.p_hv_kw == pytest.approx(transformer.p_loss_kw)


def full_output_injections(config: SiteConfig) -> dict[str, Injection]:
    injections: dict[str, Injection] = {}
    for bess in config.bess:
        injections[bess_injection(bess.id)] = Injection(1500, 300)
        injections[f"bess_aux:{bess.id}"] = Injection(bess.battery.aux_load_kw, 0)
    for pv in config.pv:
        injections[pv_injection(pv.id)] = Injection(pv.inverter.p_max_kw * 0.8, -200)
    for load in config.loads:
        injections[load_injection(load.id)] = Injection(2500, 800)
    return injections


@pytest.mark.parametrize("name", ["1bess_1pv", "2bess_1pv", "3bess_2pv"])
def test_power_balance(name: str) -> None:
    """POI P = ΣPV + ΣBESS − ΣLoad − Σaux − site losses (transformers + collector feeders)."""
    config = default_site(name)
    injections = full_output_injections(config)
    result = PandapowerSolver(build_topology(config)).solve(injections)

    generation = sum(
        value.p_kw for key, value in injections.items() if key.startswith(("bess:", "pv:"))
    )
    consumption = sum(
        value.p_kw for key, value in injections.items() if key.startswith(("load:", "bess_aux:"))
    )
    assert result.poi.p_kw == pytest.approx(
        generation - consumption - result.site_p_loss_kw, abs=0.05
    )
    assert result.site_p_loss_kw > 0


FEEDER_2KM = {"length_km": 2, "r_ohm_per_km": 0.306, "x_ohm_per_km": 0.35, "max_i_ka": 0.6}


def two_collector_site(chained: bool) -> SiteConfig:
    """bess1 on mv1 and bess2 on mv2, each behind a 2 km feeder: mv2's feeder lands on the POI
    (side by side) or on mv1 (a chain, so mv1's feeder carries both)."""
    raw = site_config_dict(n_bess=2, n_pv=0, n_loads=0)
    raw["collectors"] = [
        {"id": "mv1", "feeder": FEEDER_2KM},
        {"id": "mv2", "feeder": FEEDER_2KM, "connected_to": "mv1" if chained else "poi"},
    ]
    raw["bess"][1]["collector"] = "mv2"
    return SiteConfig.model_validate(raw)


class TestCollectorChains:
    def test_a_chained_feeder_lands_on_its_parent(self) -> None:
        lines = {line.name: line for line in build_topology(two_collector_site(chained=True)).lines}
        assert (lines["feeder:mv2"].from_bus, lines["feeder:mv2"].to_bus) == ("col:mv2", "col:mv1")
        assert (lines["feeder:mv1"].from_bus, lines["feeder:mv1"].to_bus) == ("col:mv1", "poi")
        raw = two_collector_site(chained=True).model_dump(mode="json")
        raw["collectors"][1]["feeder"] = None
        switches = build_topology(SiteConfig.model_validate(raw)).switches
        # mv1 keeps its feeder; mv2 is tied to mv1 by a closed switch.
        assert [(switch.bus, switch.other_bus) for switch in switches] == [("col:mv1", "col:mv2")]

    def test_a_shared_feeder_loses_more_and_lifts_the_far_voltage(self) -> None:
        """Losses go with I²: the shared section carries both BESS, so the chain loses more on
        the feeders, and the far collector sees both sections' voltage rise."""
        results = {}
        for chained in (False, True):
            config = two_collector_site(chained)
            results[chained] = PandapowerSolver(build_topology(config)).solve(
                full_output_injections(config)
            )
        side_by_side, chain = results[False], results[True]
        assert chain.site_p_loss_kw > side_by_side.site_p_loss_kw
        assert chain.buses["col:mv2"].vm_pu > side_by_side.buses["col:mv2"].vm_pu
        assert (
            chain.buses["col:mv2"].vm_pu > chain.buses["col:mv1"].vm_pu > chain.buses["poi"].vm_pu
        )
        # Export reaches the POI less the extra losses.
        assert chain.poi.p_kw == pytest.approx(
            side_by_side.poi.p_kw - (chain.site_p_loss_kw - side_by_side.site_p_loss_kw), abs=0.05
        )

    def test_opening_the_poi_breaker_kills_the_whole_chain(self) -> None:
        energized = energize(build_topology(two_collector_site(chained=True)), ["poi"])
        assert not energized.bus_live("col:mv1")
        assert not energized.bus_live("col:mv2")
        assert energize(build_topology(two_collector_site(chained=True)), []).bus_live("col:mv2")


@pytest.mark.parametrize("units", [1, 2, 10])
def test_scaling_converges(units: int) -> None:
    config = make_site_config(n_bess=units, n_pv=units)
    solver = PandapowerSolver(build_topology(config))
    result = solver.solve(full_output_injections(config))
    assert len(result.transformers) == 2 * units
    assert all(0.9 < bus.vm_pu < 1.1 for bus in result.buses.values())


def test_non_convergence_raises_and_solver_recovers() -> None:
    config = make_site_config()
    solver = PandapowerSolver(build_topology(config))
    with pytest.raises(NonConvergenceError):
        solver.solve({load_injection("load1"): Injection(5_000_000, 0)})  # 5 GW on 100 MVA
    result = solver.solve(full_output_injections(config))
    assert 0.9 < result.buses["poi"].vm_pu < 1.1


class TestBreakers:
    """Breakers take elements out of service; dead buses read 0 V, not a failed power flow."""

    def test_energize_follows_open_breakers(self) -> None:
        topology = build_topology(default_site("2bess_1pv"))
        normal = energize(topology, ())
        assert {"poi", lv_bus("bess1"), lv_bus("pv1")} <= normal.buses
        one_open = energize(topology, {"bess1"})
        assert lv_bus("bess1") not in one_open.buses and lv_bus("bess2") in one_open.buses
        assert not one_open.injection_live(bess_injection("bess1"))
        dead_site = energize(topology, {"poi"})
        assert "poi" not in dead_site.buses and not dead_site.injections

    def test_load_without_transformer_opens_only_itself(self) -> None:
        topology = build_topology(default_site("2bess_1pv"))  # load1 sits on the POI bus
        energization = energize(topology, {"load1"})
        assert "poi" in energization.buses
        assert not energization.injection_live(load_injection("load1"))

    def test_open_breakers_solve_with_dead_buses_at_zero(self) -> None:
        config = default_site("2bess_1pv")
        solver = PandapowerSolver(build_topology(config))
        injections = full_output_injections(config)
        normal = solver.solve(injections)
        one_open = solver.solve(injections, GridState(open_breakers=frozenset({"bess1"})))
        assert one_open.buses[lv_bus("bess1")].vm_pu == 0
        assert one_open.transformers[transformer_name("bess1")].p_hv_kw == 0
        dead = solver.solve(injections, GridState(open_breakers=frozenset({"poi"})))
        assert dead.poi.p_kw == 0 and dead.buses["poi"].vm_pu == 0
        assert all(result.p_hv_kw == 0 for result in dead.transformers.values())
        reclosed = solver.solve(injections)  # warm start reset after switching
        assert reclosed.poi.p_kw == pytest.approx(normal.poi.p_kw, rel=1e-6)

    def test_source_voltage_override(self) -> None:
        config = default_site("2bess_1pv")
        solver = PandapowerSolver(build_topology(config))
        sagged = solver.solve({}, GridState(slack_vm_pu=0.9))
        assert sagged.buses["poi"].vm_pu == pytest.approx(0.9, abs=0.01)
        assert solver.solve({}).buses["poi"].vm_pu == pytest.approx(1.0, abs=0.01)
