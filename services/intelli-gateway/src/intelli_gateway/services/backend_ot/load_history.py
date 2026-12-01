"""LoadHistorySource over backend-ot: the measured load of the point a site admin chose, as
15-minute means in kW. All backend-ot calls stay in this package. It reads the ungated client:
this is the forecast's own input, not an AI read, so the site profile gate doesn't apply."""

import math
from collections import defaultdict
from datetime import UTC, datetime, timedelta

from intelli_gateway.schemas.load_forecast import LoadPointInfo, LoadSample
from intelli_gateway.services.backend_ot.client import BackendOtClient

EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
SLOT = timedelta(minutes=15)
# One timeseries call per chunk. backend-ot thins a long window to max_points (keeping the
# extremes); a week at 5000 points is ~2-minute spacing, plenty for 15-minute means.
CHUNK = timedelta(days=7)
CHUNK_MAX_POINTS = 5000

_KW_FACTORS = {"w": 0.001, "kw": 1.0, "mw": 1000.0}


def kw_factor(unit: str | None) -> float | None:
    """Multiply a reading in this unit by the factor to get kW; None for a non-power unit."""
    return _KW_FACTORS.get((unit or "").strip().lower())


def _slot_start(moment: datetime) -> datetime:
    return EPOCH + math.floor((moment.astimezone(UTC) - EPOCH) / SLOT) * SLOT


class BackendOtLoadHistorySource:
    def __init__(self, client: BackendOtClient) -> None:
        self._client = client

    async def point(self, site_id: int, device_id: int, point_id: int) -> LoadPointInfo | None:
        if await self._client.get_site(site_id) is None:
            return None
        for device in await self._client.list_devices(site_id):
            if device.device_id != device_id or device.deleted_at is not None:
                continue
            for point in [*device.points.native, *device.points.virtual]:
                if point.id == point_id and point.deleted_at is None:
                    return LoadPointInfo(
                        device_name=device.name,
                        point_name=point.name,
                        unit=point.unit,
                        kw_factor=kw_factor(point.unit),
                    )
        return None

    async def site_timezone(self, site_id: int) -> str | None:
        site = await self._client.get_site(site_id)
        return site.timezone if site is not None else None

    async def history(
        self, site_id: int, device_id: int, point_id: int, start: datetime, end: datetime
    ) -> list[LoadSample]:
        sums: defaultdict[datetime, float] = defaultdict(float)
        counts: defaultdict[datetime, int] = defaultdict(int)
        chunk_start = start
        while chunk_start < end:
            chunk_end = min(chunk_start + CHUNK, end)
            response = await self._client.timeseries(
                site_id, device_id, [point_id], chunk_start, chunk_end, CHUNK_MAX_POINTS
            )
            series = response.readings.get(str(point_id))
            factor = kw_factor(series.unit) if series is not None else None
            if series is not None and factor is not None:
                for reading in series.timeseries:
                    if reading.value is None:
                        continue
                    moment = (
                        reading.time if reading.time.tzinfo else reading.time.replace(tzinfo=UTC)
                    )
                    if not (chunk_start <= moment < chunk_end):  # no double count at a seam
                        continue
                    slot = _slot_start(moment)
                    sums[slot] += reading.value * factor
                    counts[slot] += 1
            chunk_start = chunk_end
        # Option 3: fetch the history temperature here (Open-Meteo archive) for the same slots.
        return [
            LoadSample(
                interval_start=slot, interval_end=slot + SLOT, load_kw=sums[slot] / counts[slot]
            )
            for slot in sorted(sums)
        ]

    async def aclose(self) -> None:
        """The client is shared and closed by the wiring."""
