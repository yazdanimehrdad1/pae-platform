"""The site profile approval diff (site_profile/diff.py), as pure functions on catalogs.

Invariant guarded:
- diff_catalogs lists every difference once, in a stable order (site, devices with their points,
  functions, topology); identical catalogs give no changes; a device added or removed carries
  its points (they are not listed on their own); a device rename is one device change;
- apply_changes takes exactly the chosen changes, refuses ids that are not pending and a first
  approval without the site, and names points for their device as approved;
- points_with_pending_changes flags only approved points whose definition changed.
"""

import pytest
from doubles.models import FakeSite
from doubles.site_profile_fakes import METER_CHECK, RTE, mesa
from doubles.site_profile_store import catalog_of

from intelli_gateway.schemas.site_data import SiteFunction
from intelli_gateway.schemas.site_profile import (
    ChangeKind,
    ChangeTarget,
    ProfileChange,
    SiteCatalog,
)
from intelli_gateway.site_profile.diff import (
    apply_changes,
    diff_catalogs,
    points_with_pending_changes,
)
from intelli_gateway.utils.exceptions import InvalidRequestError


def catalog(
    site: FakeSite | None = None,
    functions: tuple[SiteFunction, ...] = (),
    without_points: tuple[str, ...] = (),
) -> SiteCatalog:
    """A Mesa test site (default: as first onboarded) as backend-ot has it, with these site
    functions and without these points (see doubles/site_profile_fakes.py)."""
    built = catalog_of(site or mesa())
    return built.model_copy(
        update={
            "functions": functions,
            "points": tuple(point for point in built.points if point.name not in without_points),
        }
    )


def summary(changes: list[ProfileChange]) -> list[tuple[str, ChangeKind]]:
    return [(change.change_id, change.kind) for change in changes]


class TestDiff:
    def test_identical_catalogs_have_no_changes(self) -> None:
        assert (
            diff_catalogs(catalog(functions=(RTE.function,)), catalog(functions=(RTE.function,)))
            == []
        )

    def test_with_nothing_approved_everything_is_added(self) -> None:
        changes = diff_catalogs(None, catalog(functions=(RTE.function,)))
        assert summary(changes) == [
            ("site", ChangeKind.ADDED),
            ("device:1", ChangeKind.ADDED),
            ("function:site-rte", ChangeKind.ADDED),
            ("topology", ChangeKind.ADDED),
        ]
        assert changes[0].summary == "site 'Mesa Test'"
        assert changes[1].summary == "new METER 'M1' with 3 points"
        assert changes[3].summary == "topology: 2 nodes, 1 connections"

    def test_site_fields_that_changed_are_named(self) -> None:
        (change,) = diff_catalogs(catalog(), catalog(mesa(site_name="Mesa Two")))
        assert (change.target, change.kind, change.fields) == (
            ChangeTarget.SITE,
            ChangeKind.CHANGED,
            ("name",),
        )
        assert change.summary == "site details changed: name"

    def test_an_added_device_carries_its_points(self) -> None:
        changes = diff_catalogs(catalog(), catalog(mesa(with_m2=True)))
        assert summary(changes) == [
            ("device:2", ChangeKind.ADDED),
            ("topology", ChangeKind.CHANGED),
        ]
        assert changes[0].device_id == 2
        assert changes[0].summary == "new METER 'M2' with 3 points"

    def test_a_removed_device_carries_its_points(self) -> None:
        changes = diff_catalogs(catalog(mesa(with_m2=True)), catalog())
        assert summary(changes) == [
            ("device:2", ChangeKind.REMOVED),
            ("topology", ChangeKind.CHANGED),
        ]
        assert changes[0].summary == "METER 'M2' removed"

    def test_a_device_rename_is_one_device_change(self) -> None:
        changes = diff_catalogs(catalog(), catalog(mesa(m1_name="X1")))
        # The topology names the device too, so it changes; no point change.
        assert summary(changes) == [
            ("device:1", ChangeKind.CHANGED),
            ("topology", ChangeKind.CHANGED),
        ]
        assert changes[0].fields == ("name",)
        assert changes[0].summary == "device 'M1' changed: name (renamed to 'X1')"

    def test_a_changed_point_names_its_fields(self) -> None:
        changes = diff_catalogs(
            catalog(), catalog(mesa(power_unit="W", status_labels={0: "stopped"}))
        )
        power = changes[0]
        assert (power.target, power.fields) == (ChangeTarget.POINT, ("unit",))
        assert power.point_name == "Power" and power.device_id == 1
        assert power.summary == "M1.Power changed: unit"
        assert summary(changes) == [
            ("point:1:Power", ChangeKind.CHANGED),
            ("point:1:Status", ChangeKind.CHANGED),
        ]
        assert changes[1].fields == ("enum_labels",)

    def test_points_added_and_removed_within_a_device(self) -> None:
        removed = diff_catalogs(catalog(), catalog(without_points=("M1.Fault",)))
        assert summary(removed) == [("point:1:Fault", ChangeKind.REMOVED)]
        assert removed[0].summary == "M1.Fault removed"
        added = diff_catalogs(catalog(without_points=("M1.Fault",)), catalog())
        assert summary(added) == [("point:1:Fault", ChangeKind.ADDED)]
        assert added[0].summary == "new point M1.Fault"

    def test_point_changes_use_the_approved_device_name(self) -> None:
        changes = diff_catalogs(catalog(), catalog(mesa(m1_name="X1", power_unit="W")))
        power = next(change for change in changes if change.target is ChangeTarget.POINT)
        assert power.change_id == "point:1:Power"
        assert power.summary == "M1.Power changed: unit"

    def test_functions_added_removed_and_changed(self) -> None:
        changed_rte = RTE.function.model_copy(update={"summary": "RTE (%), last 7 days"})
        changes = diff_catalogs(
            catalog(functions=(RTE.function, METER_CHECK.function)),
            catalog(functions=(changed_rte,)),
        )
        assert summary(changes) == [
            ("function:device-meter-check", ChangeKind.REMOVED),
            ("function:site-rte", ChangeKind.CHANGED),
        ]
        assert changes[1].fields == ("summary",)
        assert changes[1].function_name == "site-rte"
        assert changes[1].target is ChangeTarget.FUNCTION

    def test_the_order_is_site_devices_points_functions_topology(self) -> None:
        changes = diff_catalogs(
            catalog(),
            catalog(
                mesa(site_name="Mesa Two", power_unit="W", with_m2=True), functions=(RTE.function,)
            ),
        )
        assert [change.change_id for change in changes] == [
            "site",
            "point:1:Power",
            "device:2",
            "function:site-rte",
            "topology",
        ]


class TestApply:
    def test_onboarding_takes_the_site_and_only_the_chosen_rest(self) -> None:
        current = catalog(functions=(RTE.function, METER_CHECK.function))
        approved = apply_changes(None, current, ["site", "function:site-rte"])
        assert approved.site == current.site
        assert approved.devices == () and approved.points == ()
        assert approved.topology == current.topology  # taken with the site when onboarding
        assert [function.name for function in approved.functions] == ["site-rte"]

    def test_onboarding_without_the_site_is_refused(self) -> None:
        with pytest.raises(InvalidRequestError, match="'site'"):
            apply_changes(None, catalog(), ["device:1"])

    def test_ids_that_are_not_pending_are_refused(self) -> None:
        with pytest.raises(InvalidRequestError, match="device:7, point:1:Power"):
            apply_changes(catalog(), catalog(), ["point:1:Power", "device:7"])

    def test_no_chosen_changes_keep_the_approved_catalog(self) -> None:
        approved = catalog(functions=(RTE.function,))
        assert (
            apply_changes(approved, catalog(mesa(site_name="Mesa Two", with_m2=True)), [])
            == approved
        )

    def test_an_approved_rename_renames_the_points(self) -> None:
        approved = apply_changes(catalog(), catalog(mesa(m1_name="X1")), ["device:1"])
        assert [device.name for device in approved.devices] == ["X1"]
        assert [point.name for point in approved.points] == ["X1.Fault", "X1.Power", "X1.Status"]
        assert {point.device_name for point in approved.points} == {"X1"}
        assert approved.topology == catalog().topology  # topology not chosen

    def test_a_point_approved_without_its_rename_keeps_the_approved_name(self) -> None:
        approved = apply_changes(
            catalog(), catalog(mesa(m1_name="X1", power_unit="W")), ["point:1:Power"]
        )
        power = next(point for point in approved.points if point.name == "M1.Power")
        assert power.unit == "W" and power.device_name == "M1"
        assert [device.name for device in approved.devices] == ["M1"]

    def test_device_added_and_removed_with_their_points(self) -> None:
        added = apply_changes(catalog(), catalog(mesa(with_m2=True)), ["device:2"])
        assert [device.device_id for device in added.devices] == [1, 2]
        assert sum(point.device_id == 2 for point in added.points) == 3
        removed = apply_changes(added, catalog(), ["device:2"])
        assert [device.device_id for device in removed.devices] == [1]
        assert all(point.device_id == 1 for point in removed.points)

    def test_points_and_functions_added_and_removed(self) -> None:
        approved = catalog(functions=(RTE.function,), without_points=("M1.Fault",))
        current = catalog(functions=(METER_CHECK.function,))
        result = apply_changes(
            approved,
            current,
            ["point:1:Fault", "function:site-rte", "function:device-meter-check"],
        )
        assert [point.name for point in result.points] == ["M1.Fault", "M1.Power", "M1.Status"]
        assert [function.name for function in result.functions] == ["device-meter-check"]
        assert diff_catalogs(result, current) == []


class TestPendingPoints:
    def test_only_changed_approved_points_are_flagged(self) -> None:
        approved = catalog(without_points=("M1.Fault",))
        current = catalog(mesa(m1_name="X1", power_unit="W", with_m2=True))
        # Fault is new (not approved) and M2 is a new device: neither is flagged; the name is
        # the approved one.
        assert points_with_pending_changes(approved, current) == frozenset({"M1.Power"})

    def test_nothing_pending_flags_nothing(self) -> None:
        assert points_with_pending_changes(catalog(), catalog()) == frozenset()
