"""Configuration: /sites, /profiles, /schemas.

Sites and the active site are stored in Postgres, the only store for them (a fresh database gets
the default sites from a data migration). Profile scenarios are CSV files. The JSON Schema comes
from code. Every write is validated before it's stored.
"""

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field, JsonValue

from powerflow.core.asset_defaults import AssetDefaults
from powerflow.core.event_scenario_library import SiteEditCheck
from powerflow.core.site_library import ProfileSaveResult, ProfileScenarios, SiteList
from powerflow.interfaces.base import AdapterContext
from powerflow.interfaces.http.dependencies import get_context
from powerflow.interfaces.http.schemas import ErrorResponse, OpenApiResponses
from powerflow.site_config import SiteConfig
from powerflow.storage import ProfileFolder

router = APIRouter()
ERRORS: OpenApiResponses = {
    404: {"model": ErrorResponse, "description": "No such site or scenario."},
    409: {"model": ErrorResponse, "description": "Not allowed now (running, or in use)."},
    422: {"model": ErrorResponse, "description": "Invalid name or content."},
}
CSV_BODY = {
    "requestBody": {
        "required": True,
        "content": {"text/csv": {"schema": {"type": "string"}}},
        "description": "Load: timestamp,p_kw,q_kvar (or timestamp,p_kw,pf). PV: timestamp and "
        "p_kw (ac_kw source) and/or ghi_wm2 (irradiance source). Timestamps ISO 8601.",
    }
}
CSV_RESPONSE: OpenApiResponses = {
    **ERRORS,
    200: {"content": {"text/csv": {"schema": {"type": "string"}}}},
}


# -- sites -------------------------------------------------------------------------------


@router.get("/sites", response_model=SiteList, tags=["sites"], summary="Stored sites")
async def list_sites(context: AdapterContext = Depends(get_context)) -> SiteList:
    return await context.library.list_sites()


@router.get("/sites/{name}", response_model=SiteConfig, responses=ERRORS, tags=["sites"])
async def get_site(name: str, context: AdapterContext = Depends(get_context)) -> SiteConfig:
    return await context.library.get_site(name)


@router.put(
    "/sites/{name}",
    response_model=SiteConfig,
    responses=ERRORS,
    tags=["sites"],
    summary="Create or replace a stored site",
    description="Validated (schema, references, profile scenarios exist) before it's written. "
    "Every BESS, PV, load and feeder meter is stored with its `modbus_slot` (one left out gets "
    "the lowest free slot). Saving the active site reloads it and restarts its protocol "
    "interfaces, so the simulation must be stopped (409 otherwise). Event scenarios an edit "
    "makes stale don't block it: see POST /api/sites/{name}/check.",
)
async def put_site(
    name: str, config: SiteConfig, context: AdapterContext = Depends(get_context)
) -> SiteConfig:
    return await context.library.save_site(name, config)


class SiteDuplicateRequest(BaseModel):
    name: str = Field(description="The new site's name.")


@router.post(
    "/sites/{name}/duplicate",
    response_model=SiteConfig,
    status_code=201,
    responses=ERRORS,
    tags=["sites"],
    summary="Copy a site under a new name",
    description="Stores a copy of the site's config as a new custom site (409 if the name is "
    "taken). Its event scenarios are not copied.",
)
async def duplicate_site(
    name: str, request: SiteDuplicateRequest, context: AdapterContext = Depends(get_context)
) -> SiteConfig:
    return await context.library.duplicate_site(name, request.name)


@router.post(
    "/sites/{name}/check",
    response_model=SiteEditCheck,
    responses=ERRORS,
    tags=["sites"],
    summary="Check an edited site before saving it",
    description="Validates the config as PUT /api/sites/{name} would (422 if it can't be "
    "saved) without saving it, and lists the site's event scenarios the edit would make "
    "stale. A name with no stored site is a new site (no scenarios).",
)
async def check_site(
    name: str, config: SiteConfig, context: AdapterContext = Depends(get_context)
) -> SiteEditCheck:
    return await context.scenarios.check_site_edit(name, config)


@router.get(
    "/sites/{name}/default-config",
    response_model=SiteConfig,
    responses=ERRORS,
    tags=["sites"],
    summary="A default site's shipped config",
    description="The config the default site shipped with (404 for a custom site). Saving it "
    "with PUT /api/sites/{name} resets the site; its event scenarios are left as they are.",
)
async def get_default_config(
    name: str, context: AdapterContext = Depends(get_context)
) -> SiteConfig:
    return await context.library.default_config(name)


@router.get(
    "/sites/{name}/asset-defaults",
    response_model=AssetDefaults,
    responses=ERRORS,
    tags=["sites"],
    summary="Starting values for an asset added to a site",
    description="One BESS, PV, load, collector and feeder meter ready to add to the stored "
    "site: a free id and Modbus slot, the first collector, transformers matched to the grid "
    "voltage, reference ratings. A null item can't be added (its Modbus group is full, or no "
    "transformer is left to meter).",
)
async def get_asset_defaults(
    name: str, context: AdapterContext = Depends(get_context)
) -> AssetDefaults:
    return await context.library.asset_defaults(name)


@router.delete(
    "/sites/{name}", status_code=204, responses=ERRORS, tags=["sites"], summary="Delete a site"
)
async def delete_site(name: str, context: AdapterContext = Depends(get_context)) -> Response:
    await context.library.delete_site(name)
    return Response(status_code=204)


@router.post(
    "/sites/{name}/activate",
    response_model=SiteConfig,
    responses=ERRORS,
    tags=["sites"],
    summary="Load a stored site (only while stopped)",
    description="Rebuilds the network, resets the simulation, restarts the protocol interfaces "
    "the site enables (e.g. Modbus) and records the site as the one to load at startup. The "
    "engine stays stopped: POST /api/sim/start.",
)
async def activate_site(name: str, context: AdapterContext = Depends(get_context)) -> SiteConfig:
    return await context.library.activate(name)


# -- profiles ----------------------------------------------------------------------------


@router.get(
    "/profiles",
    response_model=ProfileScenarios,
    tags=["profiles"],
    summary="Profile scenarios",
)
async def list_profiles(context: AdapterContext = Depends(get_context)) -> ProfileScenarios:
    return context.library.list_profiles()


@router.get(
    "/profiles/{folder}/{scenario}",
    responses=CSV_RESPONSE,
    tags=["profiles"],
    summary="A profile scenario's CSV",
    response_class=Response,
)
async def get_profile(
    folder: ProfileFolder, scenario: str, context: AdapterContext = Depends(get_context)
) -> Response:
    return Response(content=context.library.read_profile(folder, scenario), media_type="text/csv")


@router.put(
    "/profiles/{folder}/{scenario}",
    response_model=ProfileSaveResult,
    responses=ERRORS,
    openapi_extra=CSV_BODY,
    tags=["profiles"],
    summary="Create or replace a profile scenario (CSV body)",
    description="Validated before it's written. Active-site assets using the scenario pick it "
    "up on the next step, even while running (their configured scale/loop still apply).",
)
async def put_profile(
    folder: ProfileFolder,
    scenario: str,
    request: Request,
    context: AdapterContext = Depends(get_context),
) -> ProfileSaveResult:
    text = (await request.body()).decode("utf-8", errors="replace")
    return await context.library.save_profile(folder, scenario, text)


@router.delete(
    "/profiles/{folder}/{scenario}",
    status_code=204,
    responses=ERRORS,
    tags=["profiles"],
    summary="Delete a profile scenario (409 while any stored site uses it)",
)
async def delete_profile(
    folder: ProfileFolder, scenario: str, context: AdapterContext = Depends(get_context)
) -> Response:
    await context.library.delete_profile(folder, scenario)
    return Response(status_code=204)


# -- schemas (generated from the Pydantic models; read-only) -----------------------------


@router.get("/schemas", response_model=list[str], tags=["schemas"], summary="Stored JSON Schemas")
async def list_schemas(context: AdapterContext = Depends(get_context)) -> list[str]:
    return context.library.list_schemas()


@router.get(
    "/schemas/{name}",
    response_model=dict[str, JsonValue],
    responses=ERRORS,
    tags=["schemas"],
    summary="One JSON Schema (site-config)",
)
async def get_schema(
    name: str, context: AdapterContext = Depends(get_context)
) -> dict[str, JsonValue]:
    return context.library.get_schema(name)
