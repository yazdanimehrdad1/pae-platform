"""Seed the database with development data: the mock-modbus site, or one of powerflow's
simulated sites.

Idempotent — safe to run multiple times. Skips rows that already exist (devices and points are
matched within their site, so several seeded sites can coexist). It never changes or removes what
exists, except with --replace (powerflow sites only): the site is deleted first, with its devices,
points, readings, alarms, SLD and reports, then seeded fresh (a new site id).

Run via:
    make seed-db-mock-modbus                     # copies files into the running container, runs
    make seed-db-powerflow SITE=2bess_1pv        # (dev stack: root `make seed-2bess-1pv`)
    python tests/seed_db/seed_db.py mock-modbus  # run locally (requires DB to be reachable)
    python tests/seed_db/seed_db.py powerflow 2bess_1pv
    python tests/seed_db/seed_db.py powerflow 2bess_1pv --replace   # (make ... REPLACE=1)
    make seed-db-ricu                            # the RICU site (python ... seed_db.py ricu)
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from dashboards.validation import definition_problems  # noqa: E402
from db.session import get_session  # noqa: E402
from helpers.alarms.definitions import new_user_alarm  # noqa: E402
from helpers.alarms.profile_sync import sync_site_profile_alarms  # noqa: E402
from helpers.device_points.device_standardized_points import (  # noqa: E402
    generate_standardized_points,
)
from helpers.device_points.scan_range_computation import (  # noqa: E402
    compute_device_scan_ranges,
)
from helpers.device_points.standardized_point_links import apply_point_link  # noqa: E402
from helpers.device_points.virtual_points import new_virtual_point  # noqa: E402
from helpers.profile_points.sync import sync_site_profile_points  # noqa: E402
from logger import get_logger  # noqa: E402
from reports.backend_ot_source import BackendOtReportSource  # noqa: E402
from reports.validation import definition_errors  # noqa: E402
from schemas.api_models.responses import DevicePointResponse  # noqa: E402
from schemas.dashboards.api import MAX_DASHBOARD_RANK  # noqa: E402
from schemas.db_models.orm_models import (  # noqa: E402
    AlarmDefinition,
    Base,
    CloudPollLinkRecord,
    Device,
    DevicePoint,
    PvArrayConfigRecord,
    ReportTemplate,
    Site,
    SiteDashboard,
    SiteSldRecord,
)
from schemas.tests_models import SeedData  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dev_mock_data import (  # noqa: E402
    DEVICE_POINTS,
    DEVICES,
    SITES,
    mock_modbus_edge_seed_data,
    mock_modbus_seed_data,
    site_slds,
    user_alarms,
    virtual_points,
)
from powerflow_seed import POWERFLOW_SITE_MARKER, powerflow_seed_data  # noqa: E402
from ricu_seed import ricu_seed_data  # noqa: E402

__all__ = [
    "DEVICES",
    "DEVICE_POINTS",
    "SITES",
    "mock_modbus_edge_seed_data",
    "mock_modbus_seed_data",
    "powerflow_seed_data",
    "ricu_seed_data",
    "seed",
    "site_slds",
    "user_alarms",
    "virtual_points",
]

logger = get_logger(__name__)


class NotAPowerflowSiteError(Exception):
    """--replace was asked for a site this seeder didn't create."""


class InvalidSeedDashboardError(Exception):
    """A seeded dashboard doesn't fit its site (e.g. a point or function it names is missing)."""


class InvalidSeedReportTemplateError(Exception):
    """A seeded report template can't be generated on its site (e.g. a point or function it names is missing)."""


async def seed(data: SeedData | None = None, replace: bool = False) -> None:
    """Seed one bundle (default: the mock-modbus site). With `replace`, each of the bundle's sites
    that exists is deleted first (only a powerflow-seeded one; anything else is refused), in the
    same transaction: a failure leaves the old site as it was."""
    data = data if data is not None else mock_modbus_seed_data()
    async with get_session() as session:
        if replace:
            await _delete_sites(session, [site_request.name for site_request in data.sites])

        # ------------------------------------------------------------------ #
        # 1. Sites                                                            #
        # ------------------------------------------------------------------ #
        site_by_name: dict[str, Site] = {}
        for site_request in data.sites:
            result = await session.execute(
                select(Site).where(Site.name == site_request.name)
            )
            site = result.scalar_one_or_none()
            if site is None:
                site = Site(**site_request.model_dump())
                session.add(site)
                await session.flush()
                logger.info("Created site '%s' (id=%s)", site.name, site.id)
            else:
                site.profile = site_request.profile  # keep older dev DBs in step with the seed
                site.timezone = site_request.timezone
                if site.coordinates is None and site_request.coordinates is not None:
                    site.coordinates = site_request.coordinates.model_dump(exclude_none=True)
                logger.info("Site already exists '%s' (id=%s)", site.name, site.id)
            site_by_name[site.name] = site

        # Cloud links: only where the site has none, so a link changed through the API survives a
        # re-seed. Mirrors db.cloud_links.upsert_cloud_link (PUT /api/cloud-links/site/{id}).
        for site_name, link in data.cloud_links.items():
            site = site_by_name[site_name]
            if await session.get(CloudPollLinkRecord, site.id) is not None:
                logger.info("Cloud link already exists for '%s'", site.name)
                continue
            session.add(CloudPollLinkRecord(
                site_id=site.id,
                aggregator_host=link.aggregator_host.strip(),
                aggregator_port=link.aggregator_port,
                link_type=link.link_type,
                allow_list_risk_accepted=link.allow_list_risk_accepted,
            ))
            logger.info("Created cloud link for '%s' (%s)", site.name, link.link_type)
        await session.flush()

        # ------------------------------------------------------------------ #
        # 2. Devices                                                          #
        # ------------------------------------------------------------------ #
        device_by_name: dict[str, Device] = {}
        for seed_device in data.devices:
            site = site_by_name[seed_device.site_name]

            result = await session.execute(
                select(Device).where(
                    Device.site_id == site.id, Device.name == seed_device.device.name
                )
            )
            device = result.scalar_one_or_none()
            if device is None:
                device = Device(**seed_device.device.model_dump(), site_id=site.id)
                session.add(device)
                await session.flush()
                logger.info("Created device '%s' (id=%s)", device.name, device.device_id)
            else:
                logger.info(
                    "Device already exists '%s' (id=%s)", device.name, device.device_id
                )
            device_by_name[device.name] = device

        # ------------------------------------------------------------------ #
        # 3. Device points, device by device, in the order the API creates    #
        #    them, so ids follow the same pattern as API-created devices:     #
        #    STANDARDIZED (POST /api/devices/site/{id}/devices creates them   #
        #    with the device, via the same helper), then NATIVE (added       #
        #    afterwards). VIRTUAL points come last, after every device, since  #
        #    they read points on other devices. A flush                        #
        #    after each category makes the database assign ids in that order. #
        # ------------------------------------------------------------------ #
        async def point_exists(device: Device, name: str) -> bool:
            result = await session.execute(
                select(DevicePoint).where(
                    DevicePoint.site_id == device.site_id,
                    DevicePoint.device_id == device.device_id,
                    DevicePoint.name == name,
                )
            )
            return result.scalar_one_or_none() is not None

        for device_name, device in device_by_name.items():
            # STANDARDIZED
            for point in generate_standardized_points(device.type, device.device_id, device.site_id):
                if await point_exists(device, point.name):
                    logger.info("Device point already exists '%s.%s'", device_name, point.name)
                    continue
                session.add(DevicePoint(**point.model_dump()))
                logger.info("Created standardized point '%s.%s'", device_name, point.name)
            await session.flush()

            # NATIVE
            for point in data.device_points.get(device_name, []):
                if await point_exists(device, point.name):
                    logger.info("Device point already exists '%s.%s'", device_name, point.name)
                    continue
                session.add(DevicePoint(
                    site_id=device.site_id,
                    device_id=device.device_id,
                    address=point.address,
                    name=point.name,
                    size=point.size,
                    data_type=point.data_type,
                    scale_factor=point.scale_factor if point.scale_factor is not None else 1.0,
                    unit=point.unit,
                    poll_kind=point.poll_kind,
                    category=point.category,
                    point_class=point.point_class,
                    severity=point.severity,
                    byte_order=point.byte_order,
                    word_order=point.word_order,
                    bitfield_detail=point.bitfield_detail,
                    enum_detail=point.enum_detail,
                    record_enabled=point.record_enabled,
                ))
                logger.info(
                    "Created device point '%s.%s' (addr=%s)",
                    device_name, point.name, point.address,
                )
            await session.flush()

        # VIRTUAL: after every device's NATIVE points, since they read points on other devices.
        # Built with the create path's own builder, so a seeded point equals an API-created one.
        point_ids: dict[tuple[str, str], int] = {}
        for device_name, device in device_by_name.items():
            result = await session.execute(select(DevicePoint).where(DevicePoint.device_id == device.device_id))
            point_ids.update({(device_name, point.name): point.id for point in result.scalars().all()})
        for seed_point in data.virtual_points(lambda device_name, point_name: point_ids[(device_name, point_name)]):
            device = device_by_name[seed_point.device_name]
            if await point_exists(device, seed_point.point.name):
                logger.info("Device point already exists '%s.%s'", device.name, seed_point.point.name)
                continue
            session.add(new_virtual_point(device.site_id, device.device_id, seed_point.point))
            logger.info("Created virtual point '%s.%s'", device.name, seed_point.point.name)
        await session.flush()

        # STANDARDIZED point links, with the link endpoint's own check: only where the point has
        # none, so a link changed through the API survives a re-seed.
        for seed_link in data.point_links(lambda device_name, point_name: point_ids[(device_name, point_name)]):
            point = await session.get(DevicePoint, point_ids[(seed_link.device_name, seed_link.point_name)])
            source = await session.get(DevicePoint, seed_link.link.source_point_id)
            assert point is not None and source is not None
            if point.source_point_id is not None:
                logger.info("Point already linked '%s.%s'", seed_link.device_name, point.name)
                continue
            apply_point_link(point, source, seed_link.link)
            logger.info("Linked '%s.%s' to '%s'", seed_link.device_name, point.name, source.name)
        await session.flush()

        # ------------------------------------------------------------------ #
        # 4. Recompute scan_ranges from each device's active NATIVE points    #
        # ------------------------------------------------------------------ #
        for device in device_by_name.values():
            if device.scan_ranges_locked:
                logger.info(
                    "Scan ranges locked for '%s' — leaving untouched", device.name
                )
                continue

            points_result = await session.execute(
                select(DevicePoint).where(
                    DevicePoint.device_id == device.device_id,
                    DevicePoint.category == "NATIVE",
                    DevicePoint.deleted_at.is_(None),
                )
            )
            native_points = [
                DevicePointResponse.model_validate(point)
                for point in points_result.scalars().all()
            ]
            device.scan_ranges = compute_device_scan_ranges(native_points).model_dump()
            logger.info("Computed scan ranges for '%s': %s", device.name, device.scan_ranges)

        # ------------------------------------------------------------------ #
        # 5. Sync device_count on each site                                   #
        # ------------------------------------------------------------------ #
        for site in site_by_name.values():
            count_result = await session.execute(
                select(func.count()).select_from(Device).where(Device.site_id == site.id)
            )
            site.device_count = count_result.scalar_one()

        # ------------------------------------------------------------------ #
        # 6. User alarms, built with the create path's own builder            #
        # ------------------------------------------------------------------ #
        device_ids = {name: device.device_id for name, device in device_by_name.items()}
        for seed_alarm in data.user_alarms(
            lambda device_name, point_name: point_ids[(device_name, point_name)],
            lambda device_name: device_ids[device_name],
        ):
            site = site_by_name[seed_alarm.site_name]
            existing = await session.execute(
                select(AlarmDefinition.id).where(
                    AlarmDefinition.site_id == site.id,
                    func.lower(AlarmDefinition.name) == seed_alarm.alarm.name.lower(),
                    AlarmDefinition.deleted_at.is_(None),
                )
            )
            if existing.first() is not None:
                logger.info("Alarm already exists '%s.%s'", site.name, seed_alarm.alarm.name)
                continue
            session.add(new_user_alarm(site.id, seed_alarm.alarm))
            logger.info("Created alarm '%s.%s'", site.name, seed_alarm.alarm.name)

        # ------------------------------------------------------------------ #
        # 7. Single line diagrams: only where the site has none, so edits     #
        #    saved through the API survive a re-seed                          #
        # ------------------------------------------------------------------ #
        for site_name, sld in data.site_slds(
            lambda device_name, point_name: point_ids[(device_name, point_name)],
            lambda device_name: device_ids[device_name],
        ).items():
            site = site_by_name[site_name]
            if await session.get(SiteSldRecord, site.id) is not None:
                logger.info("Single line diagram already exists for '%s'", site.name)
                continue
            session.add(SiteSldRecord(site_id=site.id, document=sld))
            logger.info("Created single line diagram for '%s'", site.name)

        # ------------------------------------------------------------------ #
        # 8. PV array configs: only where the device has none, so edits       #
        #    saved through the API survive a re-seed                          #
        # ------------------------------------------------------------------ #
        for device_name, pv_array in data.pv_arrays.items():
            device = device_by_name[device_name]
            if await session.get(PvArrayConfigRecord, device.device_id) is not None:
                logger.info("PV array config already exists for '%s'", device.name)
                continue
            session.add(PvArrayConfigRecord(device_id=device.device_id, **pv_array.model_dump()))
            logger.info("Created PV array config for '%s'", device.name)

        seeded_site_ids = [site.id for site in site_by_name.values()]
        await session.commit()

    # 9. Profile alarms and virtual points: what POST /api/sites and POST ./devices do (one row per
    # alarm and per virtual point the site's profile declares).
    for site_id in seeded_site_ids:
        await sync_site_profile_alarms(site_id)
        await sync_site_profile_points(site_id)

    # 10. Report templates: after the profile sync, so they can use profile virtual points; only
    # where the site has no template of that name, so edits saved through the API survive a re-seed.
    await _seed_report_templates(data, seeded_site_ids)
    # 11. Dashboards: the same way (by name, so edits survive a re-seed), on the site's free ranks.
    await _seed_dashboards(data, seeded_site_ids)
    logger.info("Seeding complete.")


@dataclass(frozen=True)
class _SeededIds:
    """The seeded sites' ids by name, and resolvers from device / point names to ids."""

    site_ids_by_name: dict[str, int]
    device_ids: dict[str, int]
    point_ids: dict[tuple[str, str], int]

    def point_id(self, device_name: str, point_name: str) -> int:
        return self.point_ids[(device_name, point_name)]

    def device_id(self, device_name: str) -> int:
        return self.device_ids[device_name]


async def _seeded_ids(session: AsyncSession, site_ids: list[int]) -> _SeededIds:
    devices = (await session.execute(select(Device).where(Device.site_id.in_(site_ids)))).scalars().all()
    device_names = {device.device_id: device.name for device in devices}
    points = (
        await session.execute(
            select(DevicePoint).where(DevicePoint.site_id.in_(site_ids), DevicePoint.deleted_at.is_(None))
        )
    ).scalars().all()
    return _SeededIds(
        site_ids_by_name=dict(
            (await session.execute(select(Site.name, Site.id).where(Site.id.in_(site_ids)))).tuples().all()
        ),
        device_ids={device.name: device.device_id for device in devices},
        point_ids={(device_names[point.device_id], point.name): point.id for point in points},
    )


async def _seed_report_templates(data: SeedData, site_ids: list[int]) -> None:
    async with get_session() as session:
        ids = await _seeded_ids(session, site_ids)
        site_ids_by_name = ids.site_ids_by_name
        report_source = BackendOtReportSource()
        for seed_template in data.report_templates(ids.point_id, ids.device_id):
            site_id = site_ids_by_name[seed_template.site_name]
            template = seed_template.template
            existing = await session.execute(
                select(ReportTemplate.id).where(
                    ReportTemplate.site_id == site_id, func.lower(ReportTemplate.name) == template.name.lower()
                )
            )
            if existing.first() is not None:
                logger.info("Report template already exists '%s.%s'", seed_template.site_name, template.name)
                continue
            context = await report_source.get_site_context(site_id)
            assert context is not None
            errors = definition_errors(template.definition, context)
            if errors:
                raise InvalidSeedReportTemplateError(
                    f"report template '{template.name}' on '{seed_template.site_name}': {'; '.join(errors)}"
                )
            session.add(ReportTemplate(
                site_id=site_id, name=template.name, description=template.description, definition=template.definition
            ))
            logger.info("Created report template '%s.%s'", seed_template.site_name, template.name)
        await session.commit()


async def _seed_dashboards(data: SeedData, site_ids: list[int]) -> None:
    """Each seed dashboard the site has none of that name of, checked against the site (a problem
    stops the seed), after the site's other dashboards, on its lowest free rank (none when all
    MAX_DASHBOARD_RANK are taken). Writes rows directly, so it mirrors repository.create_dashboard."""
    async with get_session() as session:
        ids = await _seeded_ids(session, site_ids)
        report_source = BackendOtReportSource()
        for seed_dashboard in data.dashboards(ids.point_id, ids.device_id):
            site_id = ids.site_ids_by_name[seed_dashboard.site_name]
            dashboard = seed_dashboard.dashboard
            label = f"'{seed_dashboard.site_name}.{dashboard.name}'"
            existing = await session.execute(
                select(SiteDashboard.id).where(
                    SiteDashboard.site_id == site_id, func.lower(SiteDashboard.name) == dashboard.name.lower()
                )
            )
            if existing.first() is not None:
                logger.info("Dashboard already exists %s", label)
                continue
            context = await report_source.get_site_context(site_id)
            assert context is not None
            problems = definition_problems(dashboard.definition, context)
            if problems:
                raise InvalidSeedDashboardError(f"dashboard {label}: {'; '.join(problems)}")
            last_position = await session.scalar(
                select(func.max(SiteDashboard.position)).where(SiteDashboard.site_id == site_id)
            )
            taken_ranks = set(
                (await session.execute(
                    select(SiteDashboard.rank).where(SiteDashboard.site_id == site_id, SiteDashboard.rank.is_not(None))
                )).scalars().all()
            )
            free_ranks = [rank for rank in range(1, MAX_DASHBOARD_RANK + 1) if rank not in taken_ranks]
            session.add(SiteDashboard(
                site_id=site_id,
                name=dashboard.name,
                description=dashboard.description,
                position=0 if last_position is None else last_position + 1,
                rank=free_ranks[0] if free_ranks else None,
                definition=dashboard.definition,
            ))
            await session.flush()
            logger.info("Created dashboard %s", label)
        await session.commit()


def site_cascade_tables() -> list[str]:
    """`sites` and every table that references it, directly or through another such table
    (read from the ORM's foreign keys), sorted: the rows a site delete can reach."""
    tables = Base.metadata.tables
    reached = {Site.__tablename__}
    grew = True
    while grew:
        grew = False
        for table in tables.values():
            if table.name not in reached and any(
                foreign_key.column.table.name in reached for foreign_key in table.foreign_keys
            ):
                reached.add(table.name)
                grew = True
    return sorted(reached)


async def _delete_sites(session: AsyncSession, names: list[str]) -> None:
    for name in names:
        site = (await session.execute(select(Site).where(Site.name == name))).scalar_one_or_none()
        if site is None:
            continue
        if POWERFLOW_SITE_MARKER not in (site.description or ""):
            raise NotAPowerflowSiteError(
                f"site '{name}' (id={site.id}) wasn't seeded from powerflow: not replacing it"
            )
        # The delete cascades through the site's whole history, which on a long-running stack
        # takes minutes. Meanwhile the poller, alarm job and report worker keep inserting rows
        # that reference rows the cascade is deleting, and the two transactions deadlock. Locking
        # those tables first makes the writers wait for this commit instead. SHARE ROW EXCLUSIVE
        # blocks inserts, updates and deletes but not reads or FK checks.
        tables = ", ".join(site_cascade_tables())
        await session.execute(text(f"LOCK TABLE {tables} IN SHARE ROW EXCLUSIVE MODE"))
        # Everything of the site goes with it (ON DELETE CASCADE: devices, points, readings,
        # alarms, SLD, reports, dashboards, PV arrays).
        await session.execute(delete(Site).where(Site.id == site.id))
        await session.flush()
        session.expunge_all()
        logger.info("Deleted site '%s' (id=%s) to seed it again", name, site.id)


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed backend-ot's database with dev data.")
    sources = parser.add_subparsers(dest="source")
    sources.add_parser("mock-modbus", help="the mock-modbus site (Alpha Solar Farm), the default")
    sources.add_parser(
        "mock-modbus-edge", help="the edge-mode site on the mock-modbus devices (Site With Edge Box)"
    )
    sources.add_parser("ricu", help="the RICU site (RTAC aggregator + flywheel read directly)")
    powerflow = sources.add_parser("powerflow", help="one of powerflow's simulated default sites")
    powerflow.add_argument("site", help="powerflow site, e.g. 2bess_1pv")
    powerflow.add_argument(
        "--replace",
        action="store_true",
        help="delete the site (and its history) first, then seed it fresh",
    )
    args = parser.parse_args()
    if args.source == "powerflow":
        data = powerflow_seed_data(args.site)
    elif args.source == "ricu":
        data = ricu_seed_data()
    elif args.source == "mock-modbus-edge":
        data = mock_modbus_edge_seed_data()
    else:
        data = mock_modbus_seed_data()
    asyncio.run(seed(data, replace=getattr(args, "replace", False)))


if __name__ == "__main__":
    main()
