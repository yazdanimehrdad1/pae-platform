"""
What /api/site-dashboards does: a site's dashboards, built and arranged by engineers in the UI.

backend-ot stores each dashboard and checks it against its site (dashboards.validation): a save
whose definition names a point, device or site function that isn't on the site is refused (400,
with `errors`), and a read returns what stopped fitting since as `problems`.
"""

import db.devices as devices_db
from dashboards import repository
from dashboards.validation import definition_problems
from reports.backend_ot_source import BackendOtReportSource
from schemas.dashboards import DashboardDefinition
from schemas.dashboards.api import (
    SiteDashboardCreateRequest,
    SiteDashboardOrderRequest,
    SiteDashboardRankingRequest,
    SiteDashboardResponse,
    SiteDashboardUpdateRequest,
)
from schemas.reports.internal import ReportSiteContext
from utils.exceptions import NotFoundError, ValidationError

# The site context (site, devices with points, site functions) is the one reports are checked
# against; reading it through the reports' in-process source keeps one definition of it.
_site_source = BackendOtReportSource()


async def _site_context(site_id: int) -> ReportSiteContext:
    context = await _site_source.get_site_context(site_id)
    if context is None:
        raise NotFoundError(f"Site {site_id} not found")
    return context


async def _named_problems(
    definitions: list[DashboardDefinition], context: ReportSiteContext
) -> list[list[str]]:
    """Each definition's problems. Only when there are some, the site's deleted devices and points
    are read too, so the problems name what was deleted instead of giving its id."""
    problems = [definition_problems(definition, context) for definition in definitions]
    if not any(problems):
        return problems
    all_devices = await devices_db.get_all_devices(context.site.site_id, include_deleted=True)
    return [
        definition_problems(definition, context, all_devices) if found else found
        for definition, found in zip(definitions, problems, strict=True)
    ]


async def _check(definition: DashboardDefinition, context: ReportSiteContext) -> None:
    [problems] = await _named_problems([definition], context)
    if problems:
        raise ValidationError(
            f"The dashboard doesn't fit site {context.site.site_id}: {'; '.join(problems)}",
            payload={"errors": problems},
        )


async def _with_problems(
    dashboards: list[SiteDashboardResponse], context: ReportSiteContext
) -> list[SiteDashboardResponse]:
    problems = await _named_problems([dashboard.definition for dashboard in dashboards], context)
    return [
        dashboard.model_copy(update={"problems": found})
        for dashboard, found in zip(dashboards, problems, strict=True)
    ]


async def list_dashboards(site_id: int) -> list[SiteDashboardResponse]:
    context = await _site_context(site_id)
    return await _with_problems(await repository.list_dashboards(site_id), context)


async def get_dashboard(site_id: int, dashboard_id: int) -> SiteDashboardResponse:
    context = await _site_context(site_id)
    [dashboard] = await _with_problems(
        [await repository.get_dashboard(site_id, dashboard_id)], context
    )
    return dashboard


async def create_dashboard(
    site_id: int, request: SiteDashboardCreateRequest
) -> SiteDashboardResponse:
    context = await _site_context(site_id)
    await _check(request.definition, context)
    return await repository.create_dashboard(site_id, request)


async def update_dashboard(
    site_id: int, dashboard_id: int, request: SiteDashboardUpdateRequest
) -> SiteDashboardResponse:
    context = await _site_context(site_id)
    if request.definition is not None:
        await _check(request.definition, context)
    updated = await repository.update_dashboard(site_id, dashboard_id, request)
    [dashboard] = await _with_problems([updated], context)
    return dashboard


async def delete_dashboard(site_id: int, dashboard_id: int) -> SiteDashboardResponse:
    await _site_context(site_id)
    return await repository.delete_dashboard(site_id, dashboard_id)


async def reorder_dashboards(
    site_id: int, request: SiteDashboardOrderRequest
) -> list[SiteDashboardResponse]:
    context = await _site_context(site_id)
    ordered = await repository.reorder_dashboards(site_id, request.dashboard_ids)
    return await _with_problems(ordered, context)


async def rank_dashboards(
    site_id: int, request: SiteDashboardRankingRequest
) -> list[SiteDashboardResponse]:
    context = await _site_context(site_id)
    dashboards = await repository.rank_dashboards(site_id, request.dashboard_ids)
    return await _with_problems(dashboards, context)
