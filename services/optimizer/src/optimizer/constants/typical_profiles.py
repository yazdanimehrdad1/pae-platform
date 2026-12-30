"""Typical load profiles: hand-made shapes for a study without metered data. Rough on purpose
(no climate, no holidays, northern-hemisphere seasons); replace with reference data later."""

from typing import Literal

TypicalLoadType = Literal[
    "office",
    "retail",
    "warehouse",
    "factory_1_shift",
    "factory_2_shift",
    "factory_3_shift",
    "hospital",
    "school",
    "ev_charging",
]

# How the checklist and notes name each load type.
TYPICAL_LOAD_LABELS: dict[TypicalLoadType, str] = {
    "office": "office",
    "retail": "retail",
    "warehouse": "warehouse",
    "factory_1_shift": "factory (1 shift)",
    "factory_2_shift": "factory (2 shifts)",
    "factory_3_shift": "factory (3 shifts)",
    "hospital": "hospital",
    "school": "school",
    "ev_charging": "EV charging",
}

# fmt: off
# One relative value per hour of the day (0-23, the value at the middle of the hour); the
# generator interpolates between them and scales the year to the user's min and max kW.
TYPICAL_PROFILE_WEEKDAY: dict[TypicalLoadType, tuple[float, ...]] = {
    "office": (0.30, 0.30, 0.30, 0.30, 0.30, 0.32, 0.40, 0.60, 0.85, 0.95, 1.00, 1.00,
               0.97, 1.00, 1.00, 0.97, 0.90, 0.75, 0.55, 0.45, 0.38, 0.35, 0.32, 0.30),
    "retail": (0.30, 0.30, 0.30, 0.30, 0.30, 0.30, 0.32, 0.40, 0.60, 0.85, 0.95, 0.97,
               1.00, 1.00, 0.98, 0.97, 0.97, 0.98, 1.00, 0.95, 0.85, 0.60, 0.40, 0.32),
    "warehouse": (0.35, 0.35, 0.35, 0.35, 0.35, 0.40, 0.60, 0.90, 0.95, 1.00, 1.00, 0.98,
                  0.92, 1.00, 1.00, 0.97, 0.90, 0.70, 0.50, 0.40, 0.38, 0.36, 0.35, 0.35),
    "factory_1_shift": (0.25, 0.25, 0.25, 0.25, 0.25, 0.30, 0.50, 0.95, 1.00, 1.00, 1.00, 0.98,
                        0.85, 1.00, 1.00, 0.97, 0.60, 0.35, 0.30, 0.28, 0.27, 0.26, 0.25, 0.25),
    "factory_2_shift": (0.30, 0.30, 0.30, 0.30, 0.30, 0.35, 0.70, 0.95, 1.00, 1.00, 1.00, 0.95,
                        0.88, 1.00, 1.00, 0.85, 0.98, 1.00, 1.00, 0.97, 0.95, 0.92, 0.70, 0.45),
    "factory_3_shift": (0.95, 0.97, 0.97, 0.96, 0.95, 0.92, 0.85, 0.95, 1.00, 1.00, 1.00, 0.98,
                        0.93, 1.00, 0.85, 0.95, 1.00, 1.00, 0.98, 0.97, 0.96, 0.95, 0.85, 0.93),
    "hospital": (0.65, 0.64, 0.63, 0.63, 0.64, 0.66, 0.72, 0.82, 0.95, 0.98, 1.00, 1.00,
                 0.98, 1.00, 1.00, 0.98, 0.96, 0.95, 0.90, 0.82, 0.75, 0.72, 0.68, 0.66),
    "school": (0.20, 0.20, 0.20, 0.20, 0.20, 0.22, 0.30, 0.60, 0.95, 1.00, 1.00, 0.98,
               0.95, 1.00, 0.97, 0.75, 0.50, 0.40, 0.30, 0.28, 0.25, 0.22, 0.20, 0.20),
    "ev_charging": (0.05, 0.05, 0.05, 0.05, 0.05, 0.08, 0.15, 0.40, 0.80, 0.90, 0.70, 0.60,
                    0.75, 0.70, 0.55, 0.55, 0.70, 0.95, 1.00, 0.85, 0.60, 0.40, 0.20, 0.10),
}
TYPICAL_PROFILE_WEEKEND: dict[TypicalLoadType, tuple[float, ...]] = {
    "office": (0.30,) * 9 + (0.32, 0.33, 0.33, 0.33, 0.33, 0.32) + (0.30,) * 9,
    "retail": (0.30, 0.30, 0.30, 0.30, 0.30, 0.30, 0.30, 0.35, 0.50, 0.80, 0.95, 1.00,
               1.00, 1.00, 1.00, 0.98, 0.95, 0.90, 0.80, 0.60, 0.45, 0.35, 0.32, 0.30),
    "warehouse": (0.35,) * 24,
    "factory_1_shift": (0.25,) * 24,
    "factory_2_shift": (0.30,) * 24,
    "factory_3_shift": (0.85,) * 24,
    "hospital": (0.65, 0.64, 0.63, 0.63, 0.64, 0.65, 0.68, 0.72, 0.80, 0.84, 0.86, 0.86,
                 0.85, 0.85, 0.84, 0.83, 0.82, 0.80, 0.78, 0.75, 0.72, 0.70, 0.68, 0.66),
    "school": (0.20,) * 24,
    "ev_charging": (0.05, 0.05, 0.05, 0.05, 0.05, 0.05, 0.08, 0.15, 0.30, 0.50, 0.65, 0.70,
                    0.70, 0.68, 0.65, 0.62, 0.60, 0.62, 0.65, 0.55, 0.40, 0.25, 0.12, 0.07),
}
# One factor per month (January first): cooling peaks in summer, school's summer break.
TYPICAL_PROFILE_SEASON: dict[TypicalLoadType, tuple[float, ...]] = {
    "office": (0.85, 0.83, 0.85, 0.88, 0.94, 1.00, 1.00, 1.00, 0.96, 0.90, 0.86, 0.87),
    "retail": (0.85, 0.83, 0.85, 0.88, 0.94, 1.00, 1.00, 1.00, 0.96, 0.90, 0.88, 0.92),
    "warehouse": (0.95, 0.94, 0.95, 0.96, 0.98, 1.00, 1.00, 1.00, 0.98, 0.96, 0.95, 0.95),
    "factory_1_shift": (0.95, 0.94, 0.95, 0.96, 0.98, 1.00, 1.00, 1.00, 0.98, 0.96, 0.95, 0.95),
    "factory_2_shift": (0.95, 0.94, 0.95, 0.96, 0.98, 1.00, 1.00, 1.00, 0.98, 0.96, 0.95, 0.95),
    "factory_3_shift": (0.95, 0.94, 0.95, 0.96, 0.98, 1.00, 1.00, 1.00, 0.98, 0.96, 0.95, 0.95),
    "hospital": (0.90, 0.88, 0.90, 0.92, 0.96, 1.00, 1.00, 1.00, 0.97, 0.93, 0.90, 0.90),
    "school": (0.90, 0.90, 0.88, 0.88, 0.90, 0.75, 0.45, 0.55, 0.95, 0.92, 0.90, 0.85),
    "ev_charging": (0.95, 0.95, 0.97, 0.98, 1.00, 1.00, 1.00, 1.00, 1.00, 0.98, 0.96, 0.95),
}

# fmt: on

# Variation so the days aren't identical: each day's level and each slot vary by up to this
# share, from a generator seeded by the load type and year (a rerun gives the same profile).
TYPICAL_PROFILE_DAY_VARIATION = 0.04
TYPICAL_PROFILE_SLOT_VARIATION = 0.03

# The years a typical profile may be generated for.
TYPICAL_PROFILE_MIN_YEAR = 2000
TYPICAL_PROFILE_MAX_YEAR = 2100
# The largest max kW a typical profile accepts (a sanity limit, 1 GW).
TYPICAL_PROFILE_MAX_KW = 1_000_000.0
# Saturday, as datetime.weekday() counts: Saturday and Sunday take the weekend shape.
TYPICAL_PROFILE_FIRST_WEEKEND_DAY = 5
