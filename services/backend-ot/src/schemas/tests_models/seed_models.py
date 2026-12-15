"""
Models for the development seed data in `tests/seed_db/`.

TEST-ONLY: used by the seeder and its mock data. App code must never import
`schemas.tests_models`.
"""

from collections.abc import Callable

from pydantic import BaseModel, ConfigDict, Field

from schemas.api_models.alarms import AlarmDefinitionCreateRequest
from schemas.api_models.cloud_links import CloudLinkUpsertRequest
from schemas.api_models.requests import (
    DeviceCreateRequest,
    DevicePointCreateRequest,
    PvArrayConfigUpsertRequest,
    SiteCreateRequest,
    StandardizedPointLinkRequest,
    VirtualPointCreateRequest,
)
from schemas.api_models.single_line_diagram import SiteSld
from schemas.dashboards.api import SiteDashboardCreateRequest
from schemas.reports.api import ReportTemplateCreateRequest

# Resolve a seeded point / device to its id once the rows exist: (device_name, point_name) -> id,
# device_name -> id. The hand-written parts of a seed are functions of these.
PointIdResolver = Callable[[str, str], int]
DeviceIdResolver = Callable[[str], int]


class SeedDevice(BaseModel):
    """A device to seed, tied to its site by name (resolved to site_id at seed time)."""

    site_name: str = Field(..., min_length=1)
    device: DeviceCreateRequest


class SeedVirtualPoint(BaseModel):
    """A virtual point to seed on a device (by name); its inputs are resolved to point IDs first."""

    device_name: str = Field(..., min_length=1)
    point: VirtualPointCreateRequest


class SeedPointLink(BaseModel):
    """A STANDARDIZED point to link (device and point by name); its source id is resolved first."""

    device_name: str = Field(..., min_length=1)
    point_name: str = Field(..., min_length=1)
    link: StandardizedPointLinkRequest


class SeedAlarm(BaseModel):
    """A user alarm to seed on a site (by name); its point/device ids are resolved first."""

    site_name: str = Field(..., min_length=1)
    alarm: AlarmDefinitionCreateRequest


class SeedReportTemplate(BaseModel):
    """A report template to seed on a site (by name); its point/device ids are resolved first."""

    site_name: str = Field(..., min_length=1)
    template: ReportTemplateCreateRequest


class SeedDashboard(BaseModel):
    """A dashboard to seed on a site (by name); its point/device ids are resolved first. Seeded
    dashboards get the site's free ranks (1-5) in order, so the Sites page shows them."""

    site_name: str = Field(..., min_length=1)
    dashboard: SiteDashboardCreateRequest


def _no_virtual_points(_point_id: PointIdResolver) -> list[SeedVirtualPoint]:
    return []


def _no_point_links(_point_id: PointIdResolver) -> list[SeedPointLink]:
    return []


def _no_alarms(_point_id: PointIdResolver, _device_id: DeviceIdResolver) -> list[SeedAlarm]:
    return []


def _no_slds(_point_id: PointIdResolver, _device_id: DeviceIdResolver) -> dict[str, SiteSld]:
    return {}


def _no_report_templates(
    _point_id: PointIdResolver, _device_id: DeviceIdResolver
) -> list[SeedReportTemplate]:
    return []


def _no_dashboards(_point_id: PointIdResolver, _device_id: DeviceIdResolver) -> list[SeedDashboard]:
    return []


class SeedData(BaseModel):
    """One seed: its sites, devices (with their NATIVE points, keyed by device name), and the
    parts that reference ids, built once those exist (virtual points, standardized point links,
    user alarms, SLDs, report templates, dashboards)."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    sites: list[SiteCreateRequest]
    devices: list[SeedDevice]
    device_points: dict[str, list[DevicePointCreateRequest]]
    virtual_points: Callable[[PointIdResolver], list[SeedVirtualPoint]] = _no_virtual_points
    point_links: Callable[[PointIdResolver], list[SeedPointLink]] = _no_point_links
    user_alarms: Callable[[PointIdResolver, DeviceIdResolver], list[SeedAlarm]] = _no_alarms
    site_slds: Callable[[PointIdResolver, DeviceIdResolver], dict[str, SiteSld]] = _no_slds
    report_templates: Callable[[PointIdResolver, DeviceIdResolver], list[SeedReportTemplate]] = (
        _no_report_templates
    )
    dashboards: Callable[[PointIdResolver, DeviceIdResolver], list[SeedDashboard]] = _no_dashboards
    # PV array configs, keyed by device name (PV or INVERTER devices only).
    pv_arrays: dict[str, PvArrayConfigUpsertRequest] = Field(default_factory=dict)
    # Cloud links (how the cloud poller reaches a cloud-mode site's aggregator), keyed by site name.
    cloud_links: dict[str, CloudLinkUpsertRequest] = Field(default_factory=dict)
