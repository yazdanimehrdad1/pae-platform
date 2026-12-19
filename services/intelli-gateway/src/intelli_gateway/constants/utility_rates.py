"""Utility rate constants: the lookup of electricity tariffs in OpenEI's Utility Rate Database
(URDB, services/urdb/), served to the BESS sizing page. The URL, key and timeouts are settings."""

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
