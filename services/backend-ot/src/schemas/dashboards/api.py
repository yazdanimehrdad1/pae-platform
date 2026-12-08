"""Request and response models of /api/site-dashboards."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from schemas.dashboards.definition import DashboardDefinition, PanelType, TargetRule

# How many dashboards of a site the Sites page shows (ranks 1 to this).
MAX_DASHBOARD_RANK = 5


class SiteDashboardCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=150, description="Unique per site, ignoring case")
    description: str = Field("", max_length=2000)
    definition: DashboardDefinition = Field(default_factory=DashboardDefinition)


class SiteDashboardUpdateRequest(BaseModel):
    """Omitted fields keep their value. `version` is the version being replaced: a save over a
    newer one (someone else saved in the meantime) is refused with 409."""

    model_config = ConfigDict(extra="forbid")

    version: int = Field(..., ge=1, description="The version this edit was made on")
    name: str | None = Field(None, min_length=1, max_length=150)
    description: str | None = Field(None, max_length=2000)
    definition: DashboardDefinition | None = None


class SiteDashboardOrderRequest(BaseModel):
    """Every dashboard of the site, in the order to show them."""

    model_config = ConfigDict(extra="forbid")

    dashboard_ids: list[int] = Field(..., min_length=1, max_length=200)


class SiteDashboardRankingRequest(BaseModel):
    """The site's ranked dashboards, best first: the first gets rank 1, the next 2, and so on.
    Dashboards not listed lose their rank (an empty list: none ranked)."""

    model_config = ConfigDict(extra="forbid")

    dashboard_ids: list[int] = Field(
        ..., max_length=MAX_DASHBOARD_RANK, description=f"At most {MAX_DASHBOARD_RANK} dashboards of the site, each once"
    )


class SiteDashboardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    site_id: int
    name: str
    description: str
    position: int
    rank: int | None = Field(
        ...,
        ge=1,
        le=MAX_DASHBOARD_RANK,
        description="Its place on the Sites page (1 first, unique per site); null: not shown there",
    )
    definition: DashboardDefinition
    version: int
    created_at: datetime
    updated_at: datetime
    problems: list[str] = Field(
        default_factory=list,
        description="What no longer fits the site (e.g. a deleted point), each prefixed with its panel id; empty when all is well",
    )


class PanelTargetsSpec(BaseModel):
    """What a panel type's targets may be, and how many it takes."""

    accepts: TargetRule
    min_items: int
    max_items: int


class PanelNumberSpec(BaseModel):
    """A numeric option of a panel type: its bounds (null: unbounded) and default (null: none)."""

    integer: bool
    minimum: float | None = None
    maximum: float | None = None
    default: float | None = None


class PanelTypeSpec(BaseModel):
    """One panel type, read from its panel model: what the UI may offer and backend-ot accepts."""

    type: PanelType
    targets: PanelTargetsSpec | None = Field(..., description="null: the panel takes no targets")
    max_items: dict[str, int] = Field(
        default_factory=dict, description="Most items of its other list options, by option (thresholds, device_ids)"
    )
    numbers: dict[str, PanelNumberSpec] = Field(
        default_factory=dict, description="Its numeric options, by option"
    )
