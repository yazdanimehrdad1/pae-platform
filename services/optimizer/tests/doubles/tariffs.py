"""Tariff bodies for tests (made up, not real rates)."""

from datetime import UTC, datetime
from typing import Any

from optimizer.schemas.tariffs import TariffBody

ALL_ZERO = [[0] * 24 for _ in range(12)]
# Weekdays 16:00-21:00 are period 1 (peak) in every month; everything else period 0.
WEEKDAY_PEAK = [[1 if 16 <= hour < 21 else 0 for hour in range(24)] for _ in range(12)]


def flat_tariff(
    demand_per_kw_month: float, energy_per_kwh: float, export_per_kwh: float = 0.0
) -> TariffBody:
    """One energy price and one flat demand charge, every hour of the year."""
    return TariffBody.model_validate(
        {
            "utility": "Test Utility",
            "rate_name": "Flat",
            "energy": {
                "periods": [[{"rate": energy_per_kwh}]],
                "schedule": {"weekday": ALL_ZERO, "weekend": ALL_ZERO},
            },
            "flat_demand": {"periods": [[{"rate": demand_per_kw_month}]], "months": [0] * 12},
            "export_price_per_kwh": export_per_kwh,
        }
    )


def gateway_rate(label: str = "aaaaaaaaaaaaaaaaaaaaaaa1", **fields: Any) -> dict[str, Any]:
    """A rate as intelli-gateway's GET /api/v1/utility-rates/{label} returns it (JSON)."""
    rate: dict[str, Any] = {
        "label": label,
        "utility": "Fictional Power & Light",
        "utility_eia_id": 99999,
        "name": "GS-TOU",
        "sector": "Commercial",
        "uri": f"https://apps.openei.org/IURDB/rate/view/{label}",
        "source_url": "https://example.com/tariff.pdf",
        "start_date": "2026-01-01T00:00:00Z",
        "end_date": None,
        "supersedes": None,
        "revised_at": "2026-06-01T00:00:00Z",
        "fetched_at": datetime(2026, 12, 19, tzinfo=UTC).isoformat(),
        "energy": {
            "periods": [
                [{"rate": 0.10, "adjustment": 0.0, "unit": "kWh"}],
                [{"rate": 0.25, "adjustment": 0.01, "unit": "kWh"}],
            ],
            "schedule": {"weekday": WEEKDAY_PEAK, "weekend": ALL_ZERO},
            "fuel_adjustments_monthly": None,
        },
        "demand": {
            "periods": [[{"rate": 0.0}], [{"rate": 12.5}]],
            "schedule": {"weekday": WEEKDAY_PEAK, "weekend": ALL_ZERO},
            "unit": "kW",
            "window_minutes": None,
        },
        "flat_demand": {"periods": [[{"rate": 20.0}]], "months": [0] * 12, "unit": "kW"},
        "fixed_charge": {"amount": 2.5, "per": "day"},
        "minimum_charge": None,
        "net_metering": None,
        "comments": [],
        "unsupported": [],
        "problems": [],
    }
    return rate | fields
