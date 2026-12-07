"""LoadForecastService over fakes, plus the backend-ot history source over a fake transport.

Invariant guarded: choosing a source checks the point (exists, power unit) and forecasts at
once; refresh forecasts every site with a source, keeps going when one fails, and applies
retention; the window and resolution rules of the as-forecast read; the backend-ot source
averages readings into 15-minute kW means and converts units.
"""

from datetime import UTC, datetime, timedelta

import httpx
import pytest
from doubles.load_forecast import (
    LOAD_DEVICE_ID,
    LOAD_POINT_ID,
    LOAD_SITE_ID,
    NOT_POWER_POINT_ID,
    FakeLoadHistorySource,
    InMemoryLoadForecastRepository,
)

from intelli_gateway.load_forecast.service import (
    LoadForecastService,
    LoadForecastSettings,
)
from intelli_gateway.schemas.load_forecast import LoadSource
from intelli_gateway.services.backend_ot.client import BackendOtClient
from intelli_gateway.services.backend_ot.load_history import BackendOtLoadHistorySource, kw_factor
from intelli_gateway.utils.exceptions import (
    ConfigurationError,
    InvalidRequestError,
    NotFoundError,
)
from intelli_gateway.utils.time_slots import floor_to_slot

# Monday 10:07 UTC.
NOW = datetime(2026, 6, 15, 10, 7, tzinfo=UTC)
SETTINGS = LoadForecastSettings(
    enabled=True,
    horizon_hours=24,
    lookback_days=28,
    weekday_days=10,
    weekend_days=4,
    retention_days=7,
)


class Clock:
    def __init__(self, now: datetime = NOW) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


def make_service(
    history: FakeLoadHistorySource | None = None,
    repository: InMemoryLoadForecastRepository | None = None,
    settings: LoadForecastSettings = SETTINGS,
    clock: Clock | None = None,
) -> tuple[LoadForecastService, InMemoryLoadForecastRepository]:
    repository = repository or InMemoryLoadForecastRepository()
    service = LoadForecastService(
        history or FakeLoadHistorySource(), repository, settings, clock or Clock()
    )
    return service, repository


class TestSource:
    async def test_set_source_forecasts_right_away(self) -> None:
        service, repository = make_service()
        source = await service.set_source(LOAD_SITE_ID, LOAD_DEVICE_ID, LOAD_POINT_ID, "7")
        assert source.updated_by == "7" and source.updated_at == NOW
        assert await service.get_source(LOAD_SITE_ID) == source
        (run,) = repository.forecasts
        assert run.intervals[0].interval_start == floor_to_slot(NOW)
        assert len(run.intervals) == 24 * 4

    async def test_unknown_point_is_not_found(self) -> None:
        service, _ = make_service()
        with pytest.raises(NotFoundError):
            await service.set_source(LOAD_SITE_ID, LOAD_DEVICE_ID, 999, "7")

    async def test_a_non_power_point_is_refused(self) -> None:
        service, repository = make_service()
        with pytest.raises(InvalidRequestError, match="power point"):
            await service.set_source(LOAD_SITE_ID, LOAD_DEVICE_ID, NOT_POWER_POINT_ID, "7")
        assert repository.sources == {}

    async def test_delete_source(self) -> None:
        service, _ = make_service()
        await service.set_source(LOAD_SITE_ID, LOAD_DEVICE_ID, LOAD_POINT_ID, "7")
        await service.delete_source(LOAD_SITE_ID)
        with pytest.raises(NotFoundError):
            await service.get_source(LOAD_SITE_ID)
        with pytest.raises(NotFoundError):
            await service.delete_source(LOAD_SITE_ID)


class TestRefresh:
    async def test_profile_follows_the_history(self) -> None:
        service, _ = make_service()
        await service.set_source(LOAD_SITE_ID, LOAD_DEVICE_ID, LOAD_POINT_ID, "7")
        start = floor_to_slot(NOW)
        result = await service.get_as_forecast(LOAD_SITE_ID, start, start + timedelta(hours=24))
        by_hour = {interval.interval_start.hour: interval.load_kw for interval in result.intervals}
        assert by_hour[11] == 300.0  # weekday office hours
        assert by_hour[20] == 100.0

    async def test_refresh_covers_sites_with_a_source_and_reports_failures(self) -> None:
        repository = InMemoryLoadForecastRepository()
        await repository.set_source(
            LoadSource(
                site_id=LOAD_SITE_ID,
                device_id=LOAD_DEVICE_ID,
                point_id=LOAD_POINT_ID,
                updated_by="7",
                updated_at=NOW,
            )
        )
        await repository.set_source(
            LoadSource(site_id=2002, device_id=1, point_id=1, updated_by="7", updated_at=NOW)
        )
        service, _ = make_service(repository=repository)
        result = await service.refresh()
        outcomes = {site.site_id: site for site in result.sites}
        assert outcomes[LOAD_SITE_ID].ok and outcomes[LOAD_SITE_ID].intervals == 96
        assert not outcomes[2002].ok and "not found" in (outcomes[2002].error or "")

    async def test_no_history_is_a_failed_site_not_a_crash(self) -> None:
        service, repository = make_service(history=FakeLoadHistorySource(load=lambda _: None))
        await service.set_source(LOAD_SITE_ID, LOAD_DEVICE_ID, LOAD_POINT_ID, "7")
        result = await service.refresh(LOAD_SITE_ID)
        (site,) = result.sites
        assert not site.ok and "not enough history" in (site.error or "")
        assert repository.forecasts == []

    async def test_history_window_is_the_lookback(self) -> None:
        history = FakeLoadHistorySource()
        service, _ = make_service(history=history)
        await service.set_source(LOAD_SITE_ID, LOAD_DEVICE_ID, LOAD_POINT_ID, "7")
        start, end = history.history_calls[0]
        assert end == floor_to_slot(NOW) and end - start == timedelta(days=28)

    async def test_retention(self) -> None:
        clock = Clock()
        service, repository = make_service(clock=clock)
        await service.set_source(LOAD_SITE_ID, LOAD_DEVICE_ID, LOAD_POINT_ID, "7")
        clock.now = NOW + timedelta(days=8)
        await service.refresh()
        assert [run.issued_at for run in repository.forecasts] == [clock.now]

    async def test_disabled(self) -> None:
        service, _ = make_service(
            settings=LoadForecastSettings(**{**SETTINGS.__dict__, "enabled": False})
        )
        with pytest.raises(ConfigurationError):
            await service.refresh()


class TestReads:
    async def test_window_rules(self) -> None:
        service, _ = make_service()
        with pytest.raises(InvalidRequestError):
            await service.get_as_forecast(LOAD_SITE_ID, NOW, NOW)
        with pytest.raises(InvalidRequestError):
            await service.get_as_forecast(LOAD_SITE_ID, NOW, NOW + timedelta(days=12))
        with pytest.raises(NotFoundError):
            await service.get_as_forecast(LOAD_SITE_ID, NOW, NOW + timedelta(hours=1))

    async def test_hourly_resample(self) -> None:
        service, _ = make_service()
        await service.set_source(LOAD_SITE_ID, LOAD_DEVICE_ID, LOAD_POINT_ID, "7")
        start = NOW.replace(minute=0) + timedelta(hours=1)
        result = await service.get_as_forecast(
            LOAD_SITE_ID, start, start + timedelta(hours=3), resolution_minutes=60
        )
        assert result.resolution_minutes == 60 and len(result.intervals) == 3


# --- backend-ot history source --------------------------------------------------------------

SITE_JSON = {
    "site_id": 1001,
    "client_id": "c",
    "name": "Test site",
    "operator": "o",
    "capacity": "5 MW",
    "device_count": 1,
    "created_at": "2026-06-01T00:00:00Z",
    "updated_at": "2026-06-01T00:00:00Z",
    "last_update": "2026-06-01T00:00:00Z",
    "timezone": "Europe/Berlin",
}


def _point(point_id: int, name: str, unit: str) -> dict[str, object]:
    return {
        "id": point_id,
        "site_id": 1001,
        "device_id": 41,
        "name": name,
        "address": 0,
        "size": 1,
        "data_type": "float32",
        "unit": unit,
    }


DEVICE_JSON = {
    "device_id": 41,
    "site_id": 1001,
    "name": "Site load",
    "type": "IED",
    "protocol": "Modbus",
    "host": "h",
    "port": 502,
    "server_address": 1,
    "created_at": "2026-06-01T00:00:00Z",
    "updated_at": "2026-06-01T00:00:00Z",
    "points": {
        "native": [_point(410, "W", "W")],
        "virtual": [_point(420, "Load MW", "MW"), _point(421, "Volts", "V")],
    },
}


def backend_ot(readings: list[tuple[str, float]], unit: str = "W") -> BackendOtLoadHistorySource:
    def handle(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/api/sites/1001":
            return httpx.Response(200, json=SITE_JSON)
        if path == "/api/devices/site/1001/devices":
            return httpx.Response(200, json=[DEVICE_JSON])
        if path.startswith("/api/device-point-readings/timeseries/site/1001/device/41"):
            series = {
                "id": 410,
                "name": "W",
                "data_type": "float32",
                "unit": unit,
                "timeseries": [{"time": time, "value": value} for time, value in readings],
            }
            body = {
                "meta": {"site_id": 1001, "device_id": 41, "total_count": len(readings)},
                "readings": {"410": series},
            }
            return httpx.Response(200, json=body)
        return httpx.Response(404, json={"detail": "not found"})

    client = BackendOtClient(
        "http://backend-ot.test", timeout_s=1.0, attempts=1, transport=httpx.MockTransport(handle)
    )
    return BackendOtLoadHistorySource(client)


class TestBackendOtLoadHistory:
    async def test_point_lookup_covers_native_and_virtual_points(self) -> None:
        source = backend_ot([])
        native = await source.point(1001, 41, 410)
        virtual = await source.point(1001, 41, 420)
        volts = await source.point(1001, 41, 421)
        assert native is not None and native.kw_factor == 0.001
        assert virtual is not None and virtual.kw_factor == 1000.0
        assert volts is not None and volts.kw_factor is None
        assert await source.point(1001, 41, 999) is None
        assert await source.point(1002, 41, 410) is None
        assert await source.site_timezone(1001) == "Europe/Berlin"

    async def test_readings_become_15_minute_kw_means(self) -> None:
        source = backend_ot(
            [
                ("2026-06-15T10:00:00Z", 1000.0),
                ("2026-06-15T10:10:00Z", 3000.0),
                ("2026-06-15T10:20:00Z", 5000.0),
            ]
        )
        start = datetime(2026, 6, 15, 10, tzinfo=UTC)
        samples = await source.history(1001, 41, 410, start, start + timedelta(hours=1))
        assert [(sample.interval_start.minute, sample.load_kw) for sample in samples] == [
            (0, 2.0),
            (15, 5.0),
        ]

    def test_kw_factor(self) -> None:
        assert kw_factor("kW") == 1.0 and kw_factor(" w ") == 0.001 and kw_factor("MW") == 1000.0
        assert kw_factor("kWh") is None and kw_factor(None) is None
