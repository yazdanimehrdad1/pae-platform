"""The sizing formulation: the sizes tried, the dispatch rules with the featured size's numbers
and the selection rule, from a study's last run."""

from typing import Any

from test_sizing_api import PV_POINT, historian_inputs, make_api

from optimizer.schemas.formulation import SizingFormulation


def limits_study_inputs() -> dict[str, Any]:
    """Historian load and PV, an import limit of 450 kW and a 3 x 3 grid of sizes."""
    load = historian_inputs(days=14)["load"]
    pv = {**load, "components": [{"device_id": 2, "point_id": PV_POINT, "label": "PV"}]}
    load = {**load, "components": [load["components"][0]]}
    return {
        "load": load,
        "pv": pv,
        "grid": {"import_limit_kw": 450},
        "candidates": {"power_kw": [100, 150, 200], "energy_kwh": [200, 350, 600]},
    }


def test_a_run_study_is_written_out_with_its_numbers() -> None:
    api = make_api()
    study_id = api.call(
        "POST", "/api/sizing/studies", {"name": "Limits", "inputs": limits_study_inputs()}
    ).json()["id"]
    assert api.call("POST", f"/api/sizing/studies/{study_id}/run").status_code == 200

    response = api.call("GET", f"/api/sizing/studies/{study_id}/formulation")
    assert response.status_code == 200, response.text
    formulation = SizingFormulation.model_validate(response.json())

    assert formulation.mode == "hold_limit_pv_first"  # a limit and PV, no demand charge
    assert formulation.decision == "(P, E) ∈ {100, 150, 200} kW × {200, 350, 600} kWh   (9 sizes)"
    assert len(formulation.candidates) == 9
    assert formulation.selection[0].applies  # a limit is given: keep the sizes that meet it
    featured = formulation.candidates[formulation.selected_index]
    rules = {rule.name: rule for rule in formulation.constraints}
    assert rules["Month target"].instances[0].text == "target[m] = 450"
    assert "Reserve for the next 24 hours" in rules
    power = f"{featured.power_kw:g}"
    assert rules["Battery power"].instances[0].text == (
        f"0 ≤ discharge[t] ≤ {power},   0 ≤ charge[t] ≤ {power}"
    )
    # The study's default SOC window (10-95 %) of the featured size's energy.
    values = {parameter.symbol: parameter.value for parameter in formulation.parameters}
    assert values["max_kwh"] == featured.energy_kwh * 0.95


def test_a_study_without_a_run_has_no_formulation() -> None:
    api = make_api()
    study_id = api.call("POST", "/api/sizing/studies", {"name": "Draft"}).json()["id"]
    response = api.call("GET", f"/api/sizing/studies/{study_id}/formulation")
    assert response.status_code == 422
    assert "run the study first" in response.json()["detail"]
