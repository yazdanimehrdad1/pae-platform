"""Tariffs: limits of the tariff library and of the bill computed from a tariff."""

# A time-of-use schedule: 12 months (January first) x 24 hours of the local day (0 = 0:00-1:00).
TARIFF_SCHEDULE_MONTHS = 12
TARIFF_SCHEDULE_HOURS = 24
# Most periods and tiers one charge may have (URDB rates use a handful).
TARIFF_MAX_PERIODS = 24
TARIFF_MAX_TIERS = 12
# Weekdays are Monday (0) to Friday (4); Saturday and Sunday use the weekend schedule. Public
# holidays are not known: they bill as the weekday they fall on.
TARIFF_FIRST_WEEKEND_DAY = 5
# Tier units the bill understands: energy tiers in kWh per month, demand tiers in kW (URDB also
# has daily and per-kW units; a tariff using one is billed at its first tier, with a note).
TARIFF_MONTHLY_ENERGY_TIER_UNITS = frozenset({"kWh", None})
# Demand units billed as kW (the profile is kW; kVA and hp need a power factor we don't have).
TARIFF_KW_DEMAND_UNITS = frozenset({"kW", None})
# Days per interval of a fixed charge, for the monthly bill.
TARIFF_DAYS_PER_YEAR = 365.25
TARIFF_MONTHS_PER_YEAR = 12
# Names: tariffs and versions.
TARIFF_NAME_MAX_LENGTH = 200
TARIFF_NOTE_MAX_LENGTH = 500
