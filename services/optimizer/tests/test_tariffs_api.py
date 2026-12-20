"""The tariff library API, in process, over in-memory stores.

Invariants guarded: a URDB rate posted as the gateway returned it becomes version 1 of an
imported tariff (named after the utility and rate unless named); a refresh with the same content
adds no version, a changed rate adds one, a different label notes the switch; a manual tariff
and a hand edit make versions, a rename alone doesn't; every version stays readable; an unknown
tariff or version is 404; a malformed body is 422; deleting a tariff a study uses is 409.
"""

import asyncio
from typing import Any

import httpx

from optimizer.app import create_app
from optimizer.fake_data.fake_historian import FakeHistorian
from optimizer.fake_data.in_memory_study_store import InMemoryStudyStore
from optimizer.fake_data.in_memory_tariff_store import InMemoryTariffStore
from optimizer.fake_data.tariffs import ALL_ZERO, flat_tariff, gateway_rate
from optimizer.scheduling.service import SchedulingService
from optimizer.schemas.tariffs import Tariff, TariffSummary, TariffVersion
from optimizer.sizing.service import SizingService
from optimizer.tariffs.service import TariffService
from optimizer.wiring import Services

LABEL = "aaaaaaaaaaaaaaaaaaaaaaa1"
NEWER_LABEL = "aaaaaaaaaaaaaaaaaaaaaaa2"


class Api:
    def __init__(self) -> None:
        studies, tariffs = InMemoryStudyStore(), InMemoryTariffStore()
        sizing = SizingService(studies, FakeHistorian(lambda _point, _moment: 1.0), tariffs)
        self.app = create_app(
            Services(
                sizing=sizing,
                tariffs=TariffService(tariffs, studies),
                scheduling=SchedulingService(sizing, tariffs),
            )
        )

    def call(self, method: str, path: str, json: Any = None) -> httpx.Response:
        async def send() -> httpx.Response:
            transport = httpx.ASGITransport(app=self.app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                return await client.request(method, path, json=json)

        return asyncio.run(send())

    def tariff(self, response: httpx.Response, status: int = 200) -> Tariff:
        assert response.status_code == status, response.text
        return Tariff.model_validate(response.json())


def imported(api: Api) -> Tariff:
    return api.tariff(api.call("POST", "/api/tariffs/urdb", {"rate": gateway_rate()}), 201)


class TestImport:
    def test_a_gateway_rate_becomes_version_1(self) -> None:
        tariff = imported(Api())
        assert tariff.source == "urdb" and tariff.current_version == 1
        assert tariff.name == "Fictional Power & Light GS-TOU"
        assert tariff.urdb_label == LABEL
        assert tariff.body.energy is not None and tariff.body.energy.periods[1][0].price == 0.26
        assert tariff.body.urdb is not None and tariff.body.urdb.label == LABEL
        assert [version.note for version in tariff.versions] == [f"Imported from URDB rate {LABEL}"]

    def test_a_name_can_be_given(self) -> None:
        api = Api()
        response = api.call("POST", "/api/tariffs/urdb", {"name": "Site 7", "rate": gateway_rate()})
        assert api.tariff(response, 201).name == "Site 7"

    def test_a_rate_that_cannot_be_billed_is_422(self) -> None:
        bad = gateway_rate()
        bad["energy"]["schedule"]["weekend"] = [[5] * 24 for _ in range(12)]
        response = Api().call("POST", "/api/tariffs/urdb", {"rate": bad})
        assert response.status_code == 422
        assert "can't be billed" in response.json()["detail"]


class TestRefresh:
    def test_the_same_rate_adds_no_version(self) -> None:
        api = Api()
        tariff = imported(api)
        again = gateway_rate(fetched_at="2026-12-20T00:00:00Z")
        refreshed = api.tariff(api.call("POST", f"/api/tariffs/{tariff.id}/urdb", {"rate": again}))
        assert refreshed.current_version == 1

    def test_a_changed_rate_adds_a_version_and_keeps_the_old_one(self) -> None:
        api = Api()
        tariff = imported(api)
        changed = gateway_rate(fixed_charge={"amount": 3.0, "per": "day"})
        refreshed = api.tariff(
            api.call("POST", f"/api/tariffs/{tariff.id}/urdb", {"rate": changed})
        )
        assert refreshed.current_version == 2
        assert refreshed.versions[0].note == f"Refreshed from URDB rate {LABEL}"
        old = TariffVersion.model_validate(
            api.call("GET", f"/api/tariffs/{tariff.id}/versions/1").json()
        )
        assert old.body.fixed_charge is not None and old.body.fixed_charge.amount == 2.5

    def test_the_replacing_rate_is_noted_as_a_switch(self) -> None:
        api = Api()
        tariff = imported(api)
        newer = gateway_rate(NEWER_LABEL, supersedes=LABEL)
        refreshed = api.tariff(api.call("POST", f"/api/tariffs/{tariff.id}/urdb", {"rate": newer}))
        assert refreshed.urdb_label == NEWER_LABEL
        assert refreshed.versions[0].note == f"Switched to URDB rate {NEWER_LABEL}"


class TestManual:
    def test_create_edit_and_rename(self) -> None:
        api = Api()
        body = flat_tariff(15, 0.12).model_dump(mode="json")
        tariff = api.tariff(api.call("POST", "/api/tariffs", {"name": "Flat", "body": body}), 201)
        assert tariff.source == "manual" and tariff.current_version == 1

        renamed = api.tariff(
            api.call("PUT", f"/api/tariffs/{tariff.id}", {"name": "Flat 2026", "body": body})
        )
        assert (renamed.name, renamed.current_version) == ("Flat 2026", 1)

        cheaper = flat_tariff(12, 0.12).model_dump(mode="json")
        edited = api.tariff(
            api.call("PUT", f"/api/tariffs/{tariff.id}", {"name": "Flat 2026", "body": cheaper})
        )
        assert edited.current_version == 2 and edited.versions[0].note == "Edited by hand"

        listed = [
            TariffSummary.model_validate(item) for item in api.call("GET", "/api/tariffs").json()
        ]
        assert [(item.name, item.current_version) for item in listed] == [("Flat 2026", 2)]

    def test_a_malformed_body_is_422(self) -> None:
        body = {
            "energy": {
                "periods": [[{"rate": 0.1}]],
                "schedule": {"weekday": ALL_ZERO[:11], "weekend": ALL_ZERO},
            }
        }
        response = Api().call("POST", "/api/tariffs", {"name": "x", "body": body})
        assert response.status_code == 422


class TestReadAndDelete:
    def test_unknown_tariff_and_version_are_404(self) -> None:
        api = Api()
        tariff = imported(api)
        assert api.call("GET", "/api/tariffs/99").status_code == 404
        assert api.call("GET", f"/api/tariffs/{tariff.id}/versions/5").status_code == 404
        assert api.call("DELETE", "/api/tariffs/99").status_code == 404

    def test_delete_refused_while_a_study_uses_it(self) -> None:
        api = Api()
        tariff = imported(api)
        inputs = {"tariff": {"tariff_id": tariff.id, "version": 1}}
        study = api.call("POST", "/api/sizing/studies", {"name": "s", "inputs": inputs}).json()
        refused = api.call("DELETE", f"/api/tariffs/{tariff.id}")
        assert refused.status_code == 409 and str(study["id"]) in refused.json()["detail"]
        api.call("DELETE", f"/api/sizing/studies/{study['id']}")
        assert api.call("DELETE", f"/api/tariffs/{tariff.id}").status_code == 204
