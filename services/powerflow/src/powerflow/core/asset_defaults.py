"""Starting values for an asset the site editor adds to a site: a free id, a free Modbus slot, the
site's first collector and grid voltage, and the ratings in constants/asset_defaults.py. Also the
Modbus layout's groups, so the editor shows addresses and free slots without knowing the layout.

Pure: the site, the profile scenarios that exist and the Modbus layout are passed in (the layout
comes from point_standard, which sits above core).
"""

from collections.abc import Iterable, Sequence

from pydantic import BaseModel, Field

from powerflow.constants.asset_defaults import (
    ASSET_DEFAULTS_BESS_AUX_LOAD_KW,
    ASSET_DEFAULTS_BESS_CAPACITY_KWH,
    ASSET_DEFAULTS_BESS_CHARGE_EFFICIENCY,
    ASSET_DEFAULTS_BESS_DISCHARGE_EFFICIENCY,
    ASSET_DEFAULTS_BESS_ID_PREFIX,
    ASSET_DEFAULTS_BESS_INVERTER_S_RATED_KVA,
    ASSET_DEFAULTS_BESS_P_CHARGE_MAX_KW,
    ASSET_DEFAULTS_BESS_P_DISCHARGE_MAX_KW,
    ASSET_DEFAULTS_BESS_RAMP_KW_PER_S,
    ASSET_DEFAULTS_BESS_SOC_INITIAL_PCT,
    ASSET_DEFAULTS_BESS_SOC_MAX_PCT,
    ASSET_DEFAULTS_BESS_SOC_MIN_PCT,
    ASSET_DEFAULTS_BESS_TRANSFORMER_I0_PCT,
    ASSET_DEFAULTS_BESS_TRANSFORMER_NO_LOAD_LOSS_KW,
    ASSET_DEFAULTS_BESS_TRANSFORMER_S_RATED_KVA,
    ASSET_DEFAULTS_BESS_TRANSFORMER_X_R,
    ASSET_DEFAULTS_BESS_TRANSFORMER_Z_PCT,
    ASSET_DEFAULTS_COLLECTOR_ID_PREFIX,
    ASSET_DEFAULTS_INVERTER_LV_KV,
    ASSET_DEFAULTS_LINE_C_NF_PER_KM,
    ASSET_DEFAULTS_LINE_LENGTH_KM,
    ASSET_DEFAULTS_LINE_MAX_I_KA,
    ASSET_DEFAULTS_LINE_R_OHM_PER_KM,
    ASSET_DEFAULTS_LINE_X_OHM_PER_KM,
    ASSET_DEFAULTS_LOAD_ID_PREFIX,
    ASSET_DEFAULTS_LOAD_NOISE_P_STD_PCT,
    ASSET_DEFAULTS_LOAD_NOISE_Q_STD_PCT,
    ASSET_DEFAULTS_LOAD_PROFILE_SCENARIO,
    ASSET_DEFAULTS_METER_ID_PREFIX,
    ASSET_DEFAULTS_PV_DC_KWP,
    ASSET_DEFAULTS_PV_ID_PREFIX,
    ASSET_DEFAULTS_PV_INVERTER_P_MAX_KW,
    ASSET_DEFAULTS_PV_INVERTER_S_RATED_KVA,
    ASSET_DEFAULTS_PV_LOSS_FACTOR,
    ASSET_DEFAULTS_PV_PROFILE_SCENARIO,
    ASSET_DEFAULTS_PV_TRANSFORMER_I0_PCT,
    ASSET_DEFAULTS_PV_TRANSFORMER_NO_LOAD_LOSS_KW,
    ASSET_DEFAULTS_PV_TRANSFORMER_S_RATED_KVA,
    ASSET_DEFAULTS_PV_TRANSFORMER_X_R,
    ASSET_DEFAULTS_PV_TRANSFORMER_Z_PCT,
)
from powerflow.constants.modbus_layout import (
    MODBUS_LAYOUT_ASSET_FIRST_SLOT,
    MODBUS_LAYOUT_FEEDER_METER_FIRST_SLOT,
    MODBUS_LAYOUT_SLOTS_PER_GROUP,
)
from powerflow.site_config import (
    BessConfig,
    LoadConfig,
    MeterConfig,
    PvConfig,
    SiteConfig,
    bess_slots,
    feeder_meter_slots,
    load_slots,
    pv_slots,
)
from powerflow.site_config.models import (
    POI_BUS_ID,
    BatteryConfig,
    BessInverterConfig,
    CollectorConfig,
    EfficiencyConfig,
    LineConfig,
    NoiseConfig,
    ProfileRef,
    PvAvailabilityConfig,
    PvAvailabilitySource,
    PvInverterConfig,
    TransformerConfig,
)


class ModbusGroupLayout(BaseModel):
    base: int = Field(description="The group's first register address.")
    first_slot: int = Field(description="The lowest slot a device of this group may take.")
    slots: int = Field(description="Slots in the group: 0 to slots - 1 (from first_slot).")


class ModbusLayout(BaseModel):
    """Where a BESS, PV, load or feeder meter sits on Modbus: group base + slot ×
    registers_per_device."""

    registers_per_device: int
    bess: ModbusGroupLayout
    pv: ModbusGroupLayout
    loads: ModbusGroupLayout
    meters: ModbusGroupLayout = Field(description="Feeder meters (the POI meter holds slot 0).")


class AssetDefaults(BaseModel):
    """One ready-to-add item of each kind for this site. A null item can't be added now: its
    Modbus group is full, or (meter) every BESS/PV/load transformer already has a meter."""

    bess: BessConfig | None
    pv: PvConfig | None
    load: LoadConfig | None
    collector: CollectorConfig
    meter: MeterConfig | None
    line: LineConfig = Field(
        description="Starting values for a line the user adds: a collector's feeder or the POI "
        "line."
    )
    modbus_layout: ModbusLayout


def asset_defaults(
    config: SiteConfig,
    load_scenarios: Sequence[str],
    pv_scenarios: Sequence[str],
    modbus_layout: ModbusLayout,
) -> AssetDefaults:
    asset_ids = {asset.id for asset in [*config.bess, *config.pv, *config.loads]}
    collector = config.collectors[0].id
    return AssetDefaults(
        bess=_bess(config, asset_ids, collector),
        pv=_pv(config, asset_ids, collector, pv_scenarios),
        load=_load(config, asset_ids, load_scenarios),
        collector=CollectorConfig(
            id=_next_id(
                ASSET_DEFAULTS_COLLECTOR_ID_PREFIX,
                {item.id for item in config.collectors} | {POI_BUS_ID},
            ),
            feeder=None,
        ),
        meter=_meter(config),
        line=default_line(),
        modbus_layout=modbus_layout,
    )


def default_line() -> LineConfig:
    return LineConfig(
        length_km=ASSET_DEFAULTS_LINE_LENGTH_KM,
        r_ohm_per_km=ASSET_DEFAULTS_LINE_R_OHM_PER_KM,
        x_ohm_per_km=ASSET_DEFAULTS_LINE_X_OHM_PER_KM,
        c_nf_per_km=ASSET_DEFAULTS_LINE_C_NF_PER_KM,
        max_i_ka=ASSET_DEFAULTS_LINE_MAX_I_KA,
    )


def _bess(config: SiteConfig, asset_ids: set[str], collector: str) -> BessConfig | None:
    slot = _free_slot(bess_slots(config).values(), MODBUS_LAYOUT_ASSET_FIRST_SLOT)
    if slot is None:
        return None
    return BessConfig(
        id=_next_id(ASSET_DEFAULTS_BESS_ID_PREFIX, asset_ids),
        modbus_slot=slot,
        collector=collector,
        inverter=BessInverterConfig(
            s_rated_kva=ASSET_DEFAULTS_BESS_INVERTER_S_RATED_KVA,
            p_discharge_max_kw=ASSET_DEFAULTS_BESS_P_DISCHARGE_MAX_KW,
            p_charge_max_kw=ASSET_DEFAULTS_BESS_P_CHARGE_MAX_KW,
            v_lv_kv=ASSET_DEFAULTS_INVERTER_LV_KV,
            ramp_kw_per_s=ASSET_DEFAULTS_BESS_RAMP_KW_PER_S,
        ),
        battery=BatteryConfig(
            capacity_kwh=ASSET_DEFAULTS_BESS_CAPACITY_KWH,
            soc_min_pct=ASSET_DEFAULTS_BESS_SOC_MIN_PCT,
            soc_max_pct=ASSET_DEFAULTS_BESS_SOC_MAX_PCT,
            soc_initial_pct=ASSET_DEFAULTS_BESS_SOC_INITIAL_PCT,
            efficiency=EfficiencyConfig(
                charge=ASSET_DEFAULTS_BESS_CHARGE_EFFICIENCY,
                discharge=ASSET_DEFAULTS_BESS_DISCHARGE_EFFICIENCY,
            ),
            aux_load_kw=ASSET_DEFAULTS_BESS_AUX_LOAD_KW,
        ),
        transformer=TransformerConfig(
            s_rated_kva=ASSET_DEFAULTS_BESS_TRANSFORMER_S_RATED_KVA,
            vn_hv_kv=config.grid.vn_kv,
            vn_lv_kv=ASSET_DEFAULTS_INVERTER_LV_KV,
            z_pct=ASSET_DEFAULTS_BESS_TRANSFORMER_Z_PCT,
            x_r=ASSET_DEFAULTS_BESS_TRANSFORMER_X_R,
            no_load_loss_kw=ASSET_DEFAULTS_BESS_TRANSFORMER_NO_LOAD_LOSS_KW,
            i0_pct=ASSET_DEFAULTS_BESS_TRANSFORMER_I0_PCT,
        ),
    )


def _pv(
    config: SiteConfig, asset_ids: set[str], collector: str, pv_scenarios: Sequence[str]
) -> PvConfig | None:
    slot = _free_slot(pv_slots(config).values(), MODBUS_LAYOUT_ASSET_FIRST_SLOT)
    scenario = _scenario(ASSET_DEFAULTS_PV_PROFILE_SCENARIO, pv_scenarios)
    if slot is None or scenario is None:
        return None
    return PvConfig(
        id=_next_id(ASSET_DEFAULTS_PV_ID_PREFIX, asset_ids),
        modbus_slot=slot,
        collector=collector,
        dc_kwp=ASSET_DEFAULTS_PV_DC_KWP,
        loss_factor=ASSET_DEFAULTS_PV_LOSS_FACTOR,
        inverter=PvInverterConfig(
            s_rated_kva=ASSET_DEFAULTS_PV_INVERTER_S_RATED_KVA,
            p_max_kw=ASSET_DEFAULTS_PV_INVERTER_P_MAX_KW,
            v_lv_kv=ASSET_DEFAULTS_INVERTER_LV_KV,
        ),
        availability=PvAvailabilityConfig(scenario=scenario, source=PvAvailabilitySource.AC_KW),
        transformer=TransformerConfig(
            s_rated_kva=ASSET_DEFAULTS_PV_TRANSFORMER_S_RATED_KVA,
            vn_hv_kv=config.grid.vn_kv,
            vn_lv_kv=ASSET_DEFAULTS_INVERTER_LV_KV,
            z_pct=ASSET_DEFAULTS_PV_TRANSFORMER_Z_PCT,
            x_r=ASSET_DEFAULTS_PV_TRANSFORMER_X_R,
            no_load_loss_kw=ASSET_DEFAULTS_PV_TRANSFORMER_NO_LOAD_LOSS_KW,
            i0_pct=ASSET_DEFAULTS_PV_TRANSFORMER_I0_PCT,
        ),
    )


def _load(
    config: SiteConfig, asset_ids: set[str], load_scenarios: Sequence[str]
) -> LoadConfig | None:
    slot = _free_slot(load_slots(config).values(), MODBUS_LAYOUT_ASSET_FIRST_SLOT)
    scenario = _scenario(ASSET_DEFAULTS_LOAD_PROFILE_SCENARIO, load_scenarios)
    if slot is None or scenario is None:
        return None
    return LoadConfig(
        id=_next_id(ASSET_DEFAULTS_LOAD_ID_PREFIX, asset_ids),
        modbus_slot=slot,
        bus=POI_BUS_ID,
        profile=ProfileRef(scenario=scenario),
        noise=NoiseConfig(
            p_std_pct=ASSET_DEFAULTS_LOAD_NOISE_P_STD_PCT,
            q_std_pct=ASSET_DEFAULTS_LOAD_NOISE_Q_STD_PCT,
        ),
    )


def _meter(config: SiteConfig) -> MeterConfig | None:
    """A meter on the first BESS/PV/load transformer that has none."""
    slot = _free_slot(feeder_meter_slots(config).values(), MODBUS_LAYOUT_FEEDER_METER_FIRST_SLOT)
    metered = {meter.transformer for meter in config.meters}
    owners = [asset.id for asset in [*config.bess, *config.pv]] + [
        load.id for load in config.loads if load.transformer is not None
    ]
    target = next((owner for owner in owners if owner not in metered), None)
    if slot is None or target is None:
        return None
    meter_ids = {meter.id for meter in config.meters}
    meter_id = ASSET_DEFAULTS_METER_ID_PREFIX + target
    if meter_id in meter_ids:
        meter_id = _next_id(meter_id + "_", meter_ids)
    return MeterConfig(id=meter_id, modbus_slot=slot, transformer=target)


def _next_id(prefix: str, taken: set[str]) -> str:
    number = 1
    while f"{prefix}{number}" in taken:
        number += 1
    return f"{prefix}{number}"


def _free_slot(taken: Iterable[int], first_slot: int) -> int | None:
    used = set(taken)
    return next(
        (slot for slot in range(first_slot, MODBUS_LAYOUT_SLOTS_PER_GROUP) if slot not in used),
        None,
    )


def _scenario(preferred: str, available: Sequence[str]) -> str | None:
    if preferred in available:
        return preferred
    return available[0] if available else None
