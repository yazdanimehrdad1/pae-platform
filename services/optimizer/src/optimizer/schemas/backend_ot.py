"""The parts of backend-ot's responses this service reads
(contracts/openapi/backend-ot.openapi.json). Extra fields are ignored: only what sizing uses is
checked."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class BackendOtModel(BaseModel):
    model_config = ConfigDict(extra="ignore")


class BackendOtSite(BackendOtModel):
    site_id: int
    name: str
    timezone: str = "UTC"


class TimeseriesReading(BackendOtModel):
    time: datetime
    value: float | None = None


class PointTimeseries(BackendOtModel):
    id: int
    name: str
    unit: str | None = None
    timeseries: list[TimeseriesReading] = []


class TimeseriesResponse(BackendOtModel):
    readings: dict[str, PointTimeseries]
