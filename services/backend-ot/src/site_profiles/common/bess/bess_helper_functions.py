"""
BESS helper functions behind common/bess/bess_functions.py. Pure: no DB, no network, no clock.

Naming: spf_common_<name> is called from outside this file (bess_functions.py or a site
package); _spf_common_<name> is only called inside it. Helpers every device type uses live in
common/shared_helper_functions.py.
"""

import math

from schemas.api_models import TimeseriesPoint
from schemas.site_profiles import (
    RoundTripEfficiencyResult,
    RoundTripEfficiencySettings,
)


def _spf_common_first_and_last_value(samples: list[TimeseriesPoint]) -> tuple[float, float] | None:
    """Oldest and newest non-null values; None with fewer than two."""
    readings = sorted((sample.time, sample.value) for sample in samples if sample.value is not None)
    if len(readings) < 2:
        return None
    return readings[0][1], readings[-1][1]


def _spf_common_stored_energy_change_kwh(
    soc_start_pct: float, soc_end_pct: float, usable_energy_kwh: float
) -> float:
    """Delta S = (SoC end - SoC start) / 100 * usable energy. > 0: ended fuller; < 0: emptier."""
    return (soc_end_pct - soc_start_pct) / 100 * usable_energy_kwh


def _spf_common_round_trip_efficiency(
    charged_kwh: float, discharged_kwh: float, stored_energy_change_kwh: float
) -> float:
    """
    Round trip efficiency (0-1) from energy in, energy out and the change in stored energy.

    Energy balance:  eta_ch * E_ch - E_dis / eta_dis = Delta S
    With symmetric losses (eta_ch = eta_dis = x) that is  E_ch*x^2 - Delta S*x - E_dis = 0, so

        x = (Delta S + sqrt(Delta S^2 + 4 * E_ch * E_dis)) / (2 * E_ch)        eta_RT = x^2

    With Delta S = 0 it is exactly E_dis / E_ch. Unlike (E_dis + Delta S) / E_ch, stored energy
    gets no credit it has not yet lost on its way out.
    """
    if charged_kwh <= 0:
        raise ValueError(f"charged_kwh must be > 0, got {charged_kwh}")
    one_way_efficiency = (
        stored_energy_change_kwh
        + math.sqrt(stored_energy_change_kwh**2 + 4 * charged_kwh * discharged_kwh)
    ) / (2 * charged_kwh)
    return one_way_efficiency**2


def spf_common_round_trip_efficiency_result(
    *,
    charged_kwh: float,
    discharged_kwh: float,
    soc_samples: list[TimeseriesPoint],
    settings: RoundTripEfficiencySettings,
) -> RoundTripEfficiencyResult:
    """
    The round trip efficiency result, or the reason it can't be trusted (status).

    The checks run in order: SoC data present, enough charged energy, SoC change small enough.
    """
    result = RoundTripEfficiencyResult(
        boundary=settings.boundary,
        status="missing_soc_data",
        round_trip_efficiency_pct=None,
        method=None,
        charged_kwh=charged_kwh,
        discharged_kwh=discharged_kwh,
        soc_start_pct=None,
        soc_end_pct=None,
        stored_energy_change_kwh=None,
    )
    soc = _spf_common_first_and_last_value(soc_samples)
    if soc is None:
        return result

    soc_start_pct, soc_end_pct = soc
    stored_energy_change_kwh = _spf_common_stored_energy_change_kwh(
        soc_start_pct, soc_end_pct, settings.usable_energy_kwh
    )
    result.soc_start_pct = soc_start_pct
    result.soc_end_pct = soc_end_pct
    result.stored_energy_change_kwh = stored_energy_change_kwh

    if charged_kwh < settings.min_charged_kwh:
        result.status = "insufficient_throughput"
    elif abs(soc_end_pct - soc_start_pct) > settings.max_soc_change_pct:
        result.status = "soc_change_too_large"
    else:
        round_trip_efficiency_pct = 100 * _spf_common_round_trip_efficiency(
            charged_kwh, discharged_kwh, stored_energy_change_kwh
        )
        result.round_trip_efficiency_pct = round_trip_efficiency_pct
        result.method = "closed_cycle" if stored_energy_change_kwh == 0 else "soc_corrected"
        result.status = "above_100_percent" if round_trip_efficiency_pct > 100 else "ok"
    return result
