"""Request bodies of the HTTP API."""

from pydantic import BaseModel, ConfigDict, Field

from optimizer.constants.tariffs import TARIFF_NAME_MAX_LENGTH
from optimizer.schemas.intelli_gateway import GatewayUtilityRate
from optimizer.schemas.sizing import ProfileSource, PvSource, StudyInputs
from optimizer.schemas.tariffs import TariffBody


class StudyWriteRequest(BaseModel):
    """Create or replace a study. Replacing its inputs clears its last result."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)
    inputs: StudyInputs = Field(default_factory=StudyInputs)


class ProfilePreviewRequest(BaseModel):
    """The profile part of a study's inputs (saved or not), to see what a run would use."""

    model_config = ConfigDict(extra="forbid")

    timezone: str | None = Field(default=None, max_length=64)
    load: ProfileSource
    pv: PvSource | None = None


class TariffWriteRequest(BaseModel):
    """A manual tariff, or a new version of any tariff edited by hand (a body equal to the
    current one only renames)."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=TARIFF_NAME_MAX_LENGTH)
    body: TariffBody


class UrdbImportRequest(BaseModel):
    """A rate exactly as intelli-gateway's `GET /api/v1/utility-rates/{label}` returned it.
    Without a name, the tariff is named after the utility and rate."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=TARIFF_NAME_MAX_LENGTH)
    rate: GatewayUtilityRate
