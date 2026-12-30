"""What a run would size against, summarised for the page's "Show my data": totals, monthly
energy and peaks, average days per season and day type, and the peak day. Pure."""

from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

from optimizer.constants.sizing import (
    SIZING_PREVIEW_FIRST_WEEKEND_DAY,
    SIZING_PREVIEW_SEASONS,
    SIZING_SLOT_HOURS,
)
from optimizer.schemas.sizing import PreviewDay, PreviewMonth, PreviewPeakDay, ProfilePreview
from optimizer.sizing.profile import Profile

_HOURS_PER_DAY = 24


def _means(sums: list[float], counts: list[int]) -> list[float]:
    return [total / count if count else 0.0 for total, count in zip(sums, counts, strict=True)]


def _average_days(
    local: list[datetime], load_kw: list[float], pv_kw: list[float] | None
) -> list[PreviewDay]:
    """Hourly means per season and day type; a group without data is left out."""
    days: list[PreviewDay] = []
    for season, months in SIZING_PREVIEW_SEASONS.items():
        for kind, is_weekend in (("weekday", False), ("weekend", True)):
            sums = [0.0] * _HOURS_PER_DAY
            pv_sums = [0.0] * _HOURS_PER_DAY
            counts = [0] * _HOURS_PER_DAY
            dates: set[str] = set()
            for index, moment in enumerate(local):
                weekend = moment.weekday() >= SIZING_PREVIEW_FIRST_WEEKEND_DAY
                if moment.month not in months or weekend != is_weekend:
                    continue
                sums[moment.hour] += load_kw[index]
                if pv_kw is not None:
                    pv_sums[moment.hour] += pv_kw[index]
                counts[moment.hour] += 1
                dates.add(moment.date().isoformat())
            if not dates:
                continue
            days.append(
                PreviewDay(
                    label=f"{season} {kind}",
                    days=len(dates),
                    load_kw=_means(sums, counts),
                    pv_kw=_means(pv_sums, counts) if pv_kw is not None else None,
                )
            )
    return days


def profile_preview(
    load: Profile, pv: Profile | None, timezone: str, notes: list[str]
) -> ProfilePreview:
    zone = ZoneInfo(timezone)
    slots = len(load.values_kw)
    times = [load.slot_start(index) for index in range(slots)]
    local = [moment.astimezone(zone) for moment in times]
    load_kw = load.values_kw
    pv_kw = [max(value, 0.0) for value in pv.values_kw] if pv is not None else None

    month_load: defaultdict[str, float] = defaultdict(float)
    month_peak: defaultdict[str, float] = defaultdict(float)
    month_pv: defaultdict[str, float] = defaultdict(float)
    for index, moment in enumerate(local):
        month = f"{moment.year:04d}-{moment.month:02d}"
        month_load[month] += load_kw[index] * SIZING_SLOT_HOURS
        month_peak[month] = max(month_peak[month], load_kw[index])
        if pv_kw is not None:
            month_pv[month] += pv_kw[index] * SIZING_SLOT_HOURS

    peak = max(range(slots), key=load_kw.__getitem__)
    peak_date = local[peak].date()
    peak_slots = [index for index in range(slots) if local[index].date() == peak_date]
    return ProfilePreview(
        timezone=timezone,
        start=load.start,
        end=load.slot_start(slots),
        days=slots * SIZING_SLOT_HOURS / _HOURS_PER_DAY,
        load_kwh=sum(load_kw) * SIZING_SLOT_HOURS,
        load_peak_kw=load_kw[peak],
        load_peak_time=times[peak],
        load_mean_kw=sum(load_kw) / slots,
        load_missing_pct=100 * load.missing_slots / slots,
        pv_kwh=sum(pv_kw) * SIZING_SLOT_HOURS if pv_kw is not None else None,
        pv_peak_kw=max(pv_kw) if pv_kw is not None else None,
        months=[
            PreviewMonth(
                month=month,
                load_kwh=month_load[month],
                load_peak_kw=month_peak[month],
                pv_kwh=month_pv[month] if pv_kw is not None else None,
            )
            for month in month_load
        ],
        typical_days=_average_days(local, load_kw, pv_kw),
        peak_day=PreviewPeakDay(
            date=peak_date.isoformat(),
            times=[times[index] for index in peak_slots],
            load_kw=[load_kw[index] for index in peak_slots],
            pv_kw=[pv_kw[index] for index in peak_slots] if pv_kw is not None else None,
        ),
        notes=notes,
    )
