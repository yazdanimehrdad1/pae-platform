"""Typical PV profiles: computed from the sun's position, clear-sky sunlight and a generic weather
mix, for a site without PV data. Rough on purpose (no local weather, no shading); replace with a
yearly estimate from a weather database later."""

from typing import Literal

TypicalPvClimate = Literal["sunny", "average", "cloudy"]

# Share of clear, partly cloudy and overcast days, and each kind's output as a share of clear sky.
# Roughly: sunny ~1800 kWh/kWp a year (deserts), average ~1500 (California, the Mediterranean),
# cloudy ~950 (northern Europe).
TYPICAL_PV_DAY_MIX: dict[TypicalPvClimate, tuple[float, float, float]] = {
    "sunny": (0.75, 0.20, 0.05),
    "average": (0.55, 0.30, 0.15),
    "cloudy": (0.15, 0.40, 0.45),
}
TYPICAL_PV_CLEAR_RANGE = (0.85, 1.0)
TYPICAL_PV_PARTLY_RANGE = (0.45, 0.85)
TYPICAL_PV_OVERCAST_RANGE = (0.10, 0.35)
# Partly cloudy days also vary slot by slot, by up to this share.
TYPICAL_PV_PARTLY_SLOT_VARIATION = 0.15

TYPICAL_PV_CLIMATE_LABELS: dict[TypicalPvClimate, str] = {
    "sunny": "sunny",
    "average": "average",
    "cloudy": "cloudy",
}

# Clear-sky global horizontal irradiance (Haurwitz): GHI = A * cos(z) * exp(-B / cos(z)), W/m2.
TYPICAL_PV_HAURWITZ_A = 1098.0
TYPICAL_PV_HAURWITZ_B = 0.057
# Of clear-sky sunlight: the direct share (the rest is diffuse), and the ground's reflectance.
TYPICAL_PV_DIRECT_SHARE = 0.8
TYPICAL_PV_ALBEDO = 0.2
# Direct light at a low sun is capped at this many times the horizontal value (no blow-up near
# sunrise and sunset).
TYPICAL_PV_MAX_BEAM_GAIN = 5.0
# Irradiance at which the panels make their rated output (W/m2), and the system's losses
# (inverter, wiring, temperature, soiling) as the share of output that is left.
TYPICAL_PV_STC_IRRADIANCE = 1000.0
TYPICAL_PV_PERFORMANCE_RATIO = 0.85
# Default tilt when none is given: the latitude, at most this many degrees.
TYPICAL_PV_MAX_DEFAULT_TILT_DEG = 35.0

TYPICAL_PV_MAX_KWP = 1_000_000.0
# The sun is due south (or north) at about 12:00 + longitude/15 hours UTC. A time zone whose
# standard offset is further than this from that is likely a wrong longitude sign or zone.
TYPICAL_PV_MAX_ZONE_GAP_H = 3.0
