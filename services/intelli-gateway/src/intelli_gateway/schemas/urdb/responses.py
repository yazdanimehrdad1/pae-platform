"""OpenEI URDB `utility_rates` response (https://openei.org/services/doc/rest/util_rates/,
version latest). Only services/urdb/client.py uses these; nothing else may depend on URDB's format.

Observed on the live API (2026-12), where it differs from the docs:
- the field is `supersedes` (the docs spell it `supercedes`); both are read
- `detail=minimal` leaves out `enddate`, `supersedes` and the charge structures
- dates are Unix seconds (UTC)
Unknown fields are ignored; `extra="allow"` on the rate keeps them so the client can list the
charges the normalized model leaves out.
"""

from pydantic import BaseModel, ConfigDict, Field


class UrdbTier(BaseModel):
    """One tier of a period: `rate` + `adj` (both $/unit), up to `max` units (None: no limit)."""

    model_config = ConfigDict(extra="ignore")

    rate: float | None = None
    adj: float | None = None
    max: float | None = None
    unit: str | None = None
    sell: float | None = None


class UrdbRate(BaseModel):
    model_config = ConfigDict(extra="allow")

    label: str
    utility: str = ""
    name: str = ""
    eiaid: int | None = None
    uri: str | None = None
    approved: bool | None = None
    is_default: bool | None = None
    sector: str | None = None
    servicetype: str | None = None
    description: str | None = None
    source: str | None = None
    startdate: int | None = None
    enddate: int | None = None
    supersedes: str | None = None
    supercedes: str | None = None
    revisions: list[int] = Field(default_factory=list[int])
    peakkwcapacitymin: float | None = None
    peakkwcapacitymax: float | None = None
    voltagecategory: str | None = None
    basicinformationcomments: str | None = None
    energycomments: str | None = None
    demandcomments: str | None = None
    dgrules: str | None = None
    demandwindow: float | None = None

    energyratestructure: list[list[UrdbTier]] | None = None
    energyweekdayschedule: list[list[int]] | None = None
    energyweekendschedule: list[list[int]] | None = None
    fueladjustmentsmonthly: list[float] | None = None

    demandratestructure: list[list[UrdbTier]] | None = None
    demandweekdayschedule: list[list[int]] | None = None
    demandweekendschedule: list[list[int]] | None = None
    demandrateunit: str | None = None

    flatdemandstructure: list[list[UrdbTier]] | None = None
    flatdemandmonths: list[int] | None = None
    flatdemandunit: str | None = None

    fixedchargefirstmeter: float | None = None
    fixedchargeunits: str | None = None
    mincharge: float | None = None
    minchargeunits: str | None = None


class UrdbResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    items: list[UrdbRate] = Field(default_factory=list[UrdbRate])
    # Set instead of items when URDB refuses the request (bad key, bad parameter).
    error: object | None = None
