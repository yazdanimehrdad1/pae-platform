"""One sizing run over a ready profile: every candidate size dispatched and valued. Pure (no I/O,
the run time is passed in); CPU-bound, so the service runs it in a worker thread."""

from datetime import datetime
from zoneinfo import ZoneInfo

from optimizer.constants.sizing import (
    SIZING_FULL_YEAR_DAYS,
    SIZING_GAP_WARNING_FRACTION,
    SIZING_SLOT_HOURS,
    SIZING_SUGGESTED_DURATIONS_H,
    SIZING_SUGGESTED_POWER_FRACTIONS,
)
from optimizer.schemas.sizing import (
    BatteryAssumptions,
    DataQuality,
    DayProfile,
    FinanceAssumptions,
    PeakShavingTariff,
    SizeCandidates,
    SizingResult,
)
from optimizer.sizing.economics import Valuation, value_candidate
from optimizer.sizing.peak_shaving import BatterySpec, Dispatch, dispatch, month_slices
from optimizer.sizing.profile import Profile
from optimizer.utils.exceptions import SizingInputError


def _round_size(value: float) -> float:
    """Two significant figures: 137.4 -> 140, 0.734 -> 0.73."""
    if value <= 0:
        return value
    return float(f"{value:.2g}")


def candidate_pairs(
    candidates: SizeCandidates, peak_kw: float
) -> tuple[list[tuple[float, float]], bool]:
    """The (power kW, energy kWh) pairs to try, and whether they were suggested."""
    if candidates.power_kw:
        pairs = [
            (power, energy) for power in candidates.power_kw for energy in candidates.energy_kwh
        ]
        return pairs, False
    pairs: list[tuple[float, float]] = []
    for fraction in SIZING_SUGGESTED_POWER_FRACTIONS:
        power = _round_size(peak_kw * fraction)
        for duration in SIZING_SUGGESTED_DURATIONS_H:
            pair = (power, _round_size(power * duration))
            if power > 0 and pair not in pairs:
                pairs.append(pair)
    return pairs, True


def data_quality(profile: Profile) -> DataQuality:
    values = profile.values_kw
    slots = len(values)
    days = slots * SIZING_SLOT_HOURS / 24
    missing = profile.missing_slots
    missing_pct = 100 * missing / slots if slots else 0.0
    warnings: list[str] = []
    if days < SIZING_FULL_YEAR_DAYS:
        warnings.append(f"Only {days:.0f} days of data: yearly savings are extrapolated from them.")
    if missing / max(slots, 1) > SIZING_GAP_WARNING_FRACTION:
        warnings.append(
            f"{missing_pct:.1f}% of the 15-minute slots had no reading and were interpolated."
        )
    return DataQuality(
        start=profile.start,
        end=profile.slot_start(slots),
        days=days,
        slots=slots,
        missing_slots=missing,
        missing_pct=missing_pct,
        peak_kw=max(values),
        mean_kw=sum(values) / slots,
        import_kwh=sum(value for value in values if value > 0) * SIZING_SLOT_HOURS,
        warnings=warnings,
    )


def _peak_day(profile: Profile, result: Dispatch, zone: ZoneInfo, spec: BatterySpec) -> DayProfile:
    values = profile.values_kw
    peak_index = max(range(len(values)), key=values.__getitem__)
    peak_date = profile.slot_start(peak_index).astimezone(zone).date()
    indexes = [
        index
        for index in range(len(values))
        if profile.slot_start(index).astimezone(zone).date() == peak_date
    ]
    return DayProfile(
        date=peak_date.isoformat(),
        times=[profile.slot_start(index) for index in indexes],
        original_kw=[values[index] for index in indexes],
        shaved_kw=[result.grid_kw[index] for index in indexes],
        battery_kw=[result.battery_kw[index] for index in indexes],
        soc_pct=[100 * result.soc_kwh[index] / spec.energy_kwh for index in indexes],
    )


def run_sizing(
    profile: Profile,
    timezone: str,
    tariff: PeakShavingTariff,
    battery: BatteryAssumptions,
    finance: FinanceAssumptions,
    candidates: SizeCandidates,
    ran_at: datetime,
) -> SizingResult:
    zone = ZoneInfo(timezone)
    quality = data_quality(profile)
    if quality.peak_kw <= 0:
        raise SizingInputError("the profile never imports power: there is no peak to shave")
    pairs, suggested = candidate_pairs(candidates, quality.peak_kw)
    months = month_slices(profile.start, len(profile.values_kw), zone)

    valuations: list[Valuation] = []
    dispatches: list[tuple[Dispatch, BatterySpec]] = []
    for power_kw, energy_kwh in pairs:
        spec = BatterySpec(
            power_kw=power_kw,
            energy_kwh=energy_kwh,
            min_soc_fraction=battery.min_soc_pct / 100,
            max_soc_fraction=battery.max_soc_pct / 100,
            round_trip_efficiency=battery.round_trip_efficiency_pct / 100,
        )
        result = dispatch(profile.values_kw, months, spec)
        valuations.append(
            value_candidate(
                profile.values_kw, months, result, power_kw, energy_kwh, tariff, battery, finance
            )
        )
        dispatches.append((result, spec))

    best_index = max(range(len(valuations)), key=lambda index: valuations[index].candidate.npv)
    best_dispatch, best_spec = dispatches[best_index]
    notes = [
        "Rule-based peak shaving with perfect knowledge of each month's load: an upper bound "
        "on what a real controller saves.",
        "Demand charge on each calendar month's highest 15-minute import; flat energy price.",
    ]
    if valuations[best_index].candidate.npv <= 0:
        notes.append("No candidate pays back over the lifetime (every NPV is negative).")
    return SizingResult(
        ran_at=ran_at,
        objective="peak_shaving",
        timezone=timezone,
        candidates_suggested=suggested,
        data_quality=quality,
        candidates=[valuation.candidate for valuation in valuations],
        best_index=best_index,
        best_months=valuations[best_index].months,
        best_peak_day=_peak_day(profile, best_dispatch, zone, best_spec),
        notes=notes,
    )
