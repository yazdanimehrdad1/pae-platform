"""An estimated PV profile on the load's 15-minute slots: the sun's position (NOAA's approximate
formulas) for the site's latitude and longitude, clear-sky sunlight (Haurwitz) on a tilted
panel, the system's losses, and a seeded weather mix per day (the same date always gets the same
weather, so a rerun gives the same answer). Pure."""

import math
import random
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from optimizer.constants.sizing import SIZING_SLOT
from optimizer.constants.typical_pv import (
    TYPICAL_PV_ALBEDO,
    TYPICAL_PV_CLEAR_RANGE,
    TYPICAL_PV_DAY_MIX,
    TYPICAL_PV_DIRECT_SHARE,
    TYPICAL_PV_HAURWITZ_A,
    TYPICAL_PV_HAURWITZ_B,
    TYPICAL_PV_MAX_BEAM_GAIN,
    TYPICAL_PV_MAX_DEFAULT_TILT_DEG,
    TYPICAL_PV_MAX_ZONE_GAP_H,
    TYPICAL_PV_OVERCAST_RANGE,
    TYPICAL_PV_PARTLY_RANGE,
    TYPICAL_PV_PARTLY_SLOT_VARIATION,
    TYPICAL_PV_PERFORMANCE_RATIO,
    TYPICAL_PV_STC_IRRADIANCE,
    TypicalPvClimate,
)
from optimizer.sizing.profile import Profile

_SLOTS_PER_DAY = int(timedelta(days=1) / SIZING_SLOT)


def default_tilt(latitude: float) -> float:
    return min(abs(latitude), TYPICAL_PV_MAX_DEFAULT_TILT_DEG)


def default_azimuth(latitude: float) -> float:
    """Facing the equator: south (180) in the northern hemisphere, north (0) in the southern."""
    return 180.0 if latitude >= 0 else 0.0


def zone_gap_hours(longitude: float, timezone: str) -> float:
    """Hours between the longitude's solar time and the zone's standard time (the smaller of its
    January and July offsets, so daylight saving doesn't count)."""
    zone = ZoneInfo(timezone)
    offsets = [
        datetime(2025, month, 1, tzinfo=UTC).astimezone(zone).utcoffset() or timedelta(0)
        for month in (1, 7)
    ]
    gap = abs(longitude / 15 - min(offsets) / timedelta(hours=1)) % 24
    return min(gap, 24 - gap)


def zone_mismatch(longitude: float, timezone: str) -> str | None:
    """A sentence when the longitude doesn't fit the zone (or the zone is unknown), else None."""
    try:
        gap = zone_gap_hours(longitude, timezone)
    except (ZoneInfoNotFoundError, ValueError):
        return f"Unknown time zone '{timezone}': use an IANA name such as America/Chicago."
    if gap <= TYPICAL_PV_MAX_ZONE_GAP_H:
        return None
    return (
        f"Longitude {longitude:g} is {gap:.0f} hours from the time zone {timezone}: check the "
        "longitude (west is negative) and the time zone, or the PV peaks at the wrong hour."
    )


def sun_position(moment: datetime, latitude: float, longitude: float) -> tuple[float, float]:
    """(cosine of the zenith angle, azimuth in degrees clockwise from north) at a UTC moment."""
    day_of_year = moment.timetuple().tm_yday
    hours = moment.hour + moment.minute / 60 + moment.second / 3600
    gamma = 2 * math.pi / 365 * (day_of_year - 1 + (hours - 12) / 24)
    equation_of_time = 229.18 * (
        0.000075
        + 0.001868 * math.cos(gamma)
        - 0.032077 * math.sin(gamma)
        - 0.014615 * math.cos(2 * gamma)
        - 0.040849 * math.sin(2 * gamma)
    )
    declination = (
        0.006918
        - 0.399912 * math.cos(gamma)
        + 0.070257 * math.sin(gamma)
        - 0.006758 * math.cos(2 * gamma)
        + 0.000907 * math.sin(2 * gamma)
        - 0.002697 * math.cos(3 * gamma)
        + 0.00148 * math.sin(3 * gamma)
    )
    solar_minutes = hours * 60 + equation_of_time + 4 * longitude
    hour_angle = math.radians(solar_minutes / 4 - 180)
    lat = math.radians(latitude)
    cos_zenith = math.sin(lat) * math.sin(declination) + math.cos(lat) * math.cos(
        declination
    ) * math.cos(hour_angle)
    # Azimuth from south (west positive), then from north.
    from_south = math.atan2(
        math.sin(hour_angle),
        math.cos(hour_angle) * math.sin(lat) - math.tan(declination) * math.cos(lat),
    )
    return cos_zenith, (math.degrees(from_south) + 180) % 360


def clear_sky_output(
    cos_zenith: float, sun_azimuth: float, tilt_deg: float, panel_azimuth_deg: float
) -> float:
    """Output as a share of the system's rating under a clear sky (0 at night)."""
    if cos_zenith <= 0:
        return 0.0
    ghi = TYPICAL_PV_HAURWITZ_A * cos_zenith * math.exp(-TYPICAL_PV_HAURWITZ_B / cos_zenith)
    tilt = math.radians(tilt_deg)
    sin_zenith = math.sqrt(max(0.0, 1 - cos_zenith**2))
    cos_incidence = cos_zenith * math.cos(tilt) + sin_zenith * math.sin(tilt) * math.cos(
        math.radians(sun_azimuth - panel_azimuth_deg)
    )
    beam_gain = min(max(cos_incidence, 0.0) / cos_zenith, TYPICAL_PV_MAX_BEAM_GAIN)
    on_panel = (
        ghi * TYPICAL_PV_DIRECT_SHARE * beam_gain
        + ghi * (1 - TYPICAL_PV_DIRECT_SHARE) * (1 + math.cos(tilt)) / 2
        + ghi * TYPICAL_PV_ALBEDO * (1 - math.cos(tilt)) / 2
    )
    return on_panel / TYPICAL_PV_STC_IRRADIANCE * TYPICAL_PV_PERFORMANCE_RATIO


def _day_weather(
    climate: TypicalPvClimate, latitude: float, longitude: float, day: str
) -> list[float]:
    """The day's output as a share of clear sky, for each 15 minutes of the solar day."""
    generator = random.Random(f"pv-{latitude:.2f}-{longitude:.2f}-{climate}-{day}")
    clear, partly, _ = TYPICAL_PV_DAY_MIX[climate]
    draw = generator.random()
    if draw < clear:
        return [generator.uniform(*TYPICAL_PV_CLEAR_RANGE)] * _SLOTS_PER_DAY
    if draw < clear + partly:
        share = generator.uniform(*TYPICAL_PV_PARTLY_RANGE)
        return [
            share
            * (
                1
                + generator.uniform(
                    -TYPICAL_PV_PARTLY_SLOT_VARIATION, TYPICAL_PV_PARTLY_SLOT_VARIATION
                )
            )
            for _ in range(_SLOTS_PER_DAY)
        ]
    return [generator.uniform(*TYPICAL_PV_OVERCAST_RANGE)] * _SLOTS_PER_DAY


def typical_pv(
    start: datetime,
    slot_count: int,
    capacity_kwp: float,
    latitude: float,
    longitude: float,
    climate: TypicalPvClimate,
    tilt_deg: float | None = None,
    azimuth_deg: float | None = None,
) -> Profile:
    """PV kW for `slot_count` slots from `start` (UTC), at each slot's middle."""
    tilt = default_tilt(latitude) if tilt_deg is None else tilt_deg
    azimuth = default_azimuth(latitude) if azimuth_deg is None else azimuth_deg
    half_slot = SIZING_SLOT / 2
    # The weather follows the solar day (UTC shifted by longitude), so a day is never split.
    solar_offset = timedelta(hours=longitude / 15)
    values: list[float] = []
    weather: dict[date, list[float]] = {}
    for index in range(slot_count):
        middle = start + SIZING_SLOT * index + half_slot
        solar = middle + solar_offset
        day = solar.date()
        if day not in weather:
            weather[day] = _day_weather(climate, latitude, longitude, day.isoformat())
        slot_of_day = (solar.hour * 60 + solar.minute) * _SLOTS_PER_DAY // (24 * 60)
        cos_zenith, sun_azimuth = sun_position(middle, latitude, longitude)
        output = clear_sky_output(cos_zenith, sun_azimuth, tilt, azimuth)
        values.append(min(max(output * weather[day][slot_of_day], 0.0), 1.0) * capacity_kwp)
    return Profile(start=start, values_kw=values, missing_slots=0)
