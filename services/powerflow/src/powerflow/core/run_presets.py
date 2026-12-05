"""Run presets: one click sets up a lifelike run of the active site's BESS.

A preset gives a range for each auto dispatch setting, the starting SOC and the round-trip
efficiency. Applying it draws every value separately for each BESS (seeded by the site's seed, the
step it is applied at and the BESS id), so two batteries of a site never run identically: each
gets its own auto dispatch override, starting SOC, efficiency and start direction.

The presets name no BESS, so the built-in list below fits every site whose batteries allow the SOC
windows. Applying one goes through the engine (`Engine.apply_run_preset`); a later manual change to
auto dispatch or a battery returns the run to manual (`RunPresetStatus.name` null).
"""

from typing import Self

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator

from powerflow.core.auto_dispatch import AutoDispatchBessSettings
from powerflow.core.battery import BessBatteryRequest
from powerflow.models.auto_dispatch import AutoDispatchDirection


class Span(BaseModel):
    """A range to draw from, uniformly; min = max for a fixed value."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    min: float = Field(ge=0)
    max: float = Field(ge=0)

    @model_validator(mode="after")
    def _ordered(self) -> Self:
        if self.min > self.max:
            raise ValueError("min must not be above max")
        return self

    def draw(self, rng: np.random.Generator) -> float:
        return float(round(rng.uniform(self.min, self.max), 1))


class BessDraw(BaseModel):
    """What applying a preset gave one BESS."""

    auto_dispatch: AutoDispatchBessSettings
    battery: BessBatteryRequest


class RunPreset(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    name: str = Field(min_length=1, max_length=64)
    label: str = Field(min_length=1, max_length=64)
    description: str
    discharge_pct: Span = Field(description="% of the discharge rating.")
    charge_pct: Span = Field(description="% of the charge rating.")
    soc_low_pct: Span = Field(description="Window low edge.")
    soc_high_pct: Span = Field(description="Window high edge (its min above soc_low_pct's max).")
    rest_s: Span = Field(description="Rest at each edge, sim s.")
    p_noise_std_pct: Span = Field(description="Power noise std, % of the target.")
    ramp_kw_per_s: Span | None = Field(default=None, description="null: no extra ramp limit.")
    initial_soc_pct: Span = Field(description="The SOC each BESS jumps to.")
    round_trip_efficiency_pct: Span

    @model_validator(mode="after")
    def _window(self) -> Self:
        if self.soc_low_pct.max >= self.soc_high_pct.min:
            raise ValueError("soc_low_pct's max must be below soc_high_pct's min")
        return self

    def draw(self, rng: np.random.Generator) -> BessDraw:
        """One BESS's values (raises ValidationError when a range goes past a setting's bounds)."""
        ramp = self.ramp_kw_per_s.draw(rng) if self.ramp_kw_per_s is not None else None
        start = (
            AutoDispatchDirection.CHARGE if rng.random() < 0.5 else AutoDispatchDirection.DISCHARGE
        )
        return BessDraw(
            auto_dispatch=AutoDispatchBessSettings(
                discharge_pct=self.discharge_pct.draw(rng),
                charge_pct=self.charge_pct.draw(rng),
                soc_low_pct=self.soc_low_pct.draw(rng),
                soc_high_pct=self.soc_high_pct.draw(rng),
                rest_s=self.rest_s.draw(rng),
                p_noise_std_pct=self.p_noise_std_pct.draw(rng),
                ramp_kw_per_s=ramp,
                start_direction=start,
            ),
            battery=BessBatteryRequest(
                soc_pct=self.initial_soc_pct.draw(rng),
                round_trip_efficiency_pct=self.round_trip_efficiency_pct.draw(rng),
            ),
        )


class RunPresetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(
        description="The preset to apply now (fresh draws each time); null = manual (nothing "
        "changes, the run is left as it is)."
    )


class RunPresetStatus(BaseModel):
    name: str | None = Field(
        description="The preset applied last; null = manual (none applied, or auto dispatch or a "
        "battery was changed by hand since)."
    )


BUILTIN_RUN_PRESETS: tuple[RunPreset, ...] = (
    RunPreset(
        name="gentle_cycling",
        label="Gentle cycling",
        description="Slow, shallow cycles in the middle of the battery at 20-40 % power, with "
        "long rests at the edges and a little power noise.",
        discharge_pct=Span(min=20, max=40),
        charge_pct=Span(min=20, max=40),
        soc_low_pct=Span(min=25, max=35),
        soc_high_pct=Span(min=65, max=75),
        rest_s=Span(min=120, max=600),
        p_noise_std_pct=Span(min=1, max=4),
        initial_soc_pct=Span(min=35, max=65),
        round_trip_efficiency_pct=Span(min=90, max=94),
    ),
    RunPreset(
        name="deep_cycling",
        label="Deep cycling",
        description="Fast, deep cycles at 70-95 % power, short rests at the edges, ramp-limited, "
        "with moderate power noise.",
        discharge_pct=Span(min=70, max=95),
        charge_pct=Span(min=70, max=95),
        soc_low_pct=Span(min=12, max=20),
        soc_high_pct=Span(min=80, max=88),
        rest_s=Span(min=30, max=120),
        p_noise_std_pct=Span(min=3, max=8),
        ramp_kw_per_s=Span(min=50, max=200),
        initial_soc_pct=Span(min=20, max=80),
        round_trip_efficiency_pct=Span(min=86, max=90),
    ),
    RunPreset(
        name="noisy_operation",
        label="Noisy operation",
        description="Mid-power cycles at 35-65 % power with heavy power noise and little rest: a "
        "busy, irregular site.",
        discharge_pct=Span(min=35, max=65),
        charge_pct=Span(min=35, max=65),
        soc_low_pct=Span(min=15, max=25),
        soc_high_pct=Span(min=75, max=85),
        rest_s=Span(min=0, max=30),
        p_noise_std_pct=Span(min=10, max=20),
        initial_soc_pct=Span(min=20, max=80),
        round_trip_efficiency_pct=Span(min=82, max=88),
    ),
)

RUN_PRESETS_BY_NAME: dict[str, RunPreset] = {preset.name: preset for preset in BUILTIN_RUN_PRESETS}
