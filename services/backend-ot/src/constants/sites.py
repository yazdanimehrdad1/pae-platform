"""Fixed values of sites: their health, their single line diagram, unit conversion."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from schemas.api_models.types import Severity

# Site health (GET /api/sites/{site_id}/health): severities from highest to lowest, the order the
# highest severity of a site is picked from.
SITE_HEALTH_SEVERITY_ORDER: tuple[Severity, ...] = ("HIGH", "MEDIUM", "LOW")

# Ids of a single line diagram's nodes and edges: lower-case words joined by '_' or '-'.
SLD_ID_PATTERN = r"^[a-z0-9]+([_-][a-z0-9]+)*$"

# Multiply a power value in this unit by the factor to get kW (site functions, SLD info boxes).
POWER_UNIT_TO_KW_FACTOR: dict[str, float] = {"W": 0.001, "kW": 1.0, "MW": 1000.0}
