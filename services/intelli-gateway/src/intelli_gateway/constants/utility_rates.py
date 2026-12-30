"""Utility rate constants: the lookup of electricity tariffs in OpenEI's Utility Rate Database
(URDB, services/urdb/), served to the BESS sizing page. The URL, key and timeouts are settings."""

from typing import Literal

# Rates one URDB request returns at most (URDB's own maximum).
UTILITY_RATES_PAGE_LIMIT = 500
# Default and largest search radius around a location, in miles. URDB matches a location to the
# utilities within this radius; at 0 it often finds only one (e.g. a city's water utility).
UTILITY_RATES_DEFAULT_RADIUS_MILES = 10
UTILITY_RATES_MAX_RADIUS_MILES = 200
# URDB's customer classes.
UTILITY_RATES_SECTORS = ("Commercial", "Industrial", "Residential", "Lighting")
# Months and hours of a URDB time-of-use schedule (month x hour of day, January first, 0 = 0:00).
UTILITY_RATES_SCHEDULE_MONTHS = 12
UTILITY_RATES_SCHEDULE_HOURS = 24
# URDB fields a rate may carry that the normalized UtilityRate does not model: a rate that uses
# one lists it in `unsupported`, so a user knows a cost estimate leaves that charge out.
UTILITY_RATES_UNSUPPORTED_FIELDS = (
    "coincidentratestructure",
    "demandratchetpercentage",
    "lookbackMonths",
    "lookbackPercent",
    "lookbackRange",
    "demandreactivepowercharge",
    "fixedchargeeaaddl",
    "energyattrs",
    "demandattrs",
    "fixedattrs",
)
# A rate's id in the rate database (URDB labels are 24 hex characters; some slack allowed).
UTILITY_RATES_LABEL_PATTERN = r"^[A-Za-z0-9]{8,64}$"
# URDB's charge units and the interval each one means.
UTILITY_RATES_CHARGE_INTERVALS: dict[str, Literal["day", "month", "year"]] = {
    "$/day": "day",
    "$/month": "month",
    "$/year": "year",
}
# Characters of a URDB error body kept in the log (it is logged, never shown to a client).
UTILITY_RATES_ERROR_LOG_CHARS = 200
