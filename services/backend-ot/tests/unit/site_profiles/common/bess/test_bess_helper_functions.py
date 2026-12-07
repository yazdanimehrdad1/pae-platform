"""
Unit tests for site_profiles.common.bess.bess_helper_functions (the pure ones).

For round trip efficiency it guards the formula on the worked example (true RTE
90.25 %, eta = 0.95 each way): exact for a closed cycle and for a battery that ended fuller
or emptier, where the plain ratio is wrong; null samples skipped rather than counted as zero;
and the statuses that withhold a result.
"""

from datetime import UTC, datetime, timedelta

import pytest

from schemas.api_models import TimeseriesPoint
from schemas.site_profiles import RoundTripEfficiencySettings
from site_profiles.common.bess.bess_helper_functions import (
    _spf_common_first_and_last_value,
    _spf_common_round_trip_efficiency,
    _spf_common_stored_energy_change_kwh,
    spf_common_round_trip_efficiency_result,
)

START = datetime(2026, 1, 15, 12, 0, tzinfo=UTC)
SETTINGS = RoundTripEfficiencySettings(
    usable_energy_kwh=100.0, boundary="ac", min_charged_kwh=10.0, max_soc_change_pct=20.0
)


def samples(values: list[float | None], step: timedelta = timedelta(minutes=30)) -> list[TimeseriesPoint]:
    return [TimeseriesPoint(time=START + step * index, value=value) for index, value in enumerate(values)]


def hourly_samples(values: list[float | None]) -> list[TimeseriesPoint]:
    return samples(values, timedelta(hours=1))


class TestRoundTripEfficiencyFormula:
    # (E_ch, E_dis, Delta S): closed cycle, ended fuller, ended emptier; all truly 90.25 %
    @pytest.mark.parametrize(
        ("charged_kwh", "discharged_kwh", "stored_energy_change_kwh"),
        [(80.0, 72.2, 0.0), (80.0, 62.7, 10.0), (80.0, 81.7, -10.0)],
    )
    def test_worked_example_is_exact(self, charged_kwh, discharged_kwh, stored_energy_change_kwh):
        assert _spf_common_round_trip_efficiency(
            charged_kwh, discharged_kwh, stored_energy_change_kwh
        ) == pytest.approx(0.9025)

    def test_closed_cycle_is_the_plain_ratio(self):
        assert _spf_common_round_trip_efficiency(50.0, 43.0, 0.0) == pytest.approx(43.0 / 50.0)

    def test_no_charged_energy_is_an_error(self):
        with pytest.raises(ValueError, match="charged_kwh must be > 0"):
            _spf_common_round_trip_efficiency(0.0, 5.0, 0.0)

    def test_stored_energy_change(self):
        assert _spf_common_stored_energy_change_kwh(50.0, 60.0, 100.0) == pytest.approx(10.0)
        assert _spf_common_stored_energy_change_kwh(50.0, 40.0, 200.0) == pytest.approx(-20.0)


class TestFirstAndLastValue:
    def test_oldest_and_newest_whatever_the_order(self):
        assert _spf_common_first_and_last_value(list(reversed(hourly_samples([50.0, None, 60.0])))) == (
            50.0,
            60.0,
        )

    @pytest.mark.parametrize("values", [[], [50.0], [None, 50.0]])
    def test_fewer_than_two_is_none(self, values):
        assert _spf_common_first_and_last_value(hourly_samples(values)) is None


class TestRoundTripEfficiencyResult:
    def result(self, soc_values, charged_kwh=80.0, discharged_kwh=62.7, settings=SETTINGS):
        return spf_common_round_trip_efficiency_result(
            charged_kwh=charged_kwh,
            discharged_kwh=discharged_kwh,
            soc_samples=hourly_samples(soc_values),
            settings=settings,
        )

    def test_soc_corrected_result(self):
        result = self.result([50.0, 55.0, 60.0])
        assert (result.status, result.method) == ("ok", "soc_corrected")
        assert result.round_trip_efficiency_pct == pytest.approx(90.25)
        assert (result.soc_start_pct, result.soc_end_pct) == (50.0, 60.0)
        assert result.stored_energy_change_kwh == pytest.approx(10.0)

    def test_closed_cycle_result(self):
        result = self.result([50.0, 50.0], discharged_kwh=72.2)
        assert (result.status, result.method) == ("ok", "closed_cycle")
        assert result.round_trip_efficiency_pct == pytest.approx(90.25)

    @pytest.mark.parametrize(
        ("soc_values", "charged_kwh", "status"),
        [
            ([50.0], 80.0, "missing_soc_data"),
            ([50.0, 50.0], 5.0, "insufficient_throughput"),
            ([20.0, 60.0], 80.0, "soc_change_too_large"),
        ],
    )
    def test_untrustworthy_windows_get_no_value(self, soc_values, charged_kwh, status):
        result = self.result(soc_values, charged_kwh=charged_kwh)
        assert (result.status, result.round_trip_efficiency_pct, result.method) == (
            status,
            None,
            None,
        )
        assert result.charged_kwh == charged_kwh  # the measured terms are still reported

    def test_above_100_percent_is_reported_and_flagged(self):
        result = self.result([50.0, 50.0], discharged_kwh=90.0)
        assert result.status == "above_100_percent"
        assert result.round_trip_efficiency_pct == pytest.approx(112.5)

    @pytest.mark.parametrize(
        "update",
        [{"usable_energy_kwh": 0.0}, {"min_charged_kwh": -1.0}, {"max_soc_change_pct": 120.0}],
    )
    def test_invalid_settings_are_rejected(self, update):
        with pytest.raises(ValueError):
            RoundTripEfficiencySettings(**(SETTINGS.model_dump() | update))
