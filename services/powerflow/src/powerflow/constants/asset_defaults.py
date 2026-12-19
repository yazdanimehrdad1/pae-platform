"""Starting values for an asset added in the site editor (GET /api/sites/{name}/asset-defaults).

They are the reference site's ratings (2bess_1pv): one 2.5 MW / 10 MWh BESS, one 5 MWac PV
plant, a load at the POI. The transformers' HV side follows the site's grid voltage; everything
else is a starting point the user edits.
"""

# -- ids: a new asset gets the prefix and the lowest unused number (bess3, pv2, mv2, ...) --------
ASSET_DEFAULTS_BESS_ID_PREFIX = "bess"
ASSET_DEFAULTS_PV_ID_PREFIX = "pv"
ASSET_DEFAULTS_LOAD_ID_PREFIX = "load"
ASSET_DEFAULTS_COLLECTOR_ID_PREFIX = "mv"
# A feeder meter is named after the asset whose transformer it meters: m_bess1, m_pv2, ...
ASSET_DEFAULTS_METER_ID_PREFIX = "m_"

# -- the inverter LV bus (kV), shared by a new BESS and PV and their step-up transformers --------
ASSET_DEFAULTS_INVERTER_LV_KV = 0.48

# -- BESS -------------------------------------------------------------------------------------
ASSET_DEFAULTS_BESS_INVERTER_S_RATED_KVA = 2750.0
ASSET_DEFAULTS_BESS_P_DISCHARGE_MAX_KW = 2500.0
ASSET_DEFAULTS_BESS_P_CHARGE_MAX_KW = 2500.0
ASSET_DEFAULTS_BESS_RAMP_KW_PER_S = 500.0
ASSET_DEFAULTS_BESS_CAPACITY_KWH = 10000.0
ASSET_DEFAULTS_BESS_SOC_MIN_PCT = 5.0
ASSET_DEFAULTS_BESS_SOC_MAX_PCT = 95.0
ASSET_DEFAULTS_BESS_SOC_INITIAL_PCT = 50.0
ASSET_DEFAULTS_BESS_CHARGE_EFFICIENCY = 0.95
ASSET_DEFAULTS_BESS_DISCHARGE_EFFICIENCY = 0.95
ASSET_DEFAULTS_BESS_AUX_LOAD_KW = 15.0
ASSET_DEFAULTS_BESS_TRANSFORMER_S_RATED_KVA = 2750.0
ASSET_DEFAULTS_BESS_TRANSFORMER_Z_PCT = 5.75
ASSET_DEFAULTS_BESS_TRANSFORMER_X_R = 7.0
ASSET_DEFAULTS_BESS_TRANSFORMER_NO_LOAD_LOSS_KW = 2.5
ASSET_DEFAULTS_BESS_TRANSFORMER_I0_PCT = 0.2

# -- PV ---------------------------------------------------------------------------------------
ASSET_DEFAULTS_PV_DC_KWP = 6500.0
ASSET_DEFAULTS_PV_LOSS_FACTOR = 0.0
ASSET_DEFAULTS_PV_INVERTER_S_RATED_KVA = 5500.0
ASSET_DEFAULTS_PV_INVERTER_P_MAX_KW = 5000.0
ASSET_DEFAULTS_PV_TRANSFORMER_S_RATED_KVA = 5500.0
ASSET_DEFAULTS_PV_TRANSFORMER_Z_PCT = 6.0
ASSET_DEFAULTS_PV_TRANSFORMER_X_R = 8.0
ASSET_DEFAULTS_PV_TRANSFORMER_NO_LOAD_LOSS_KW = 4.5
ASSET_DEFAULTS_PV_TRANSFORMER_I0_PCT = 0.2
# The PV availability scenario a new PV starts with, if it exists (else the first one there is).
ASSET_DEFAULTS_PV_PROFILE_SCENARIO = "clear_sky_high"

# -- load -------------------------------------------------------------------------------------
# The load profile scenario a new load starts with, if it exists (else the first one there is).
ASSET_DEFAULTS_LOAD_PROFILE_SCENARIO = "typical"
ASSET_DEFAULTS_LOAD_NOISE_P_STD_PCT = 1.0
ASSET_DEFAULTS_LOAD_NOISE_Q_STD_PCT = 1.0

# -- a line (a collector's feeder or the POI line), when the user adds one ----------------------
ASSET_DEFAULTS_LINE_LENGTH_KM = 1.0
ASSET_DEFAULTS_LINE_R_OHM_PER_KM = 0.306
ASSET_DEFAULTS_LINE_X_OHM_PER_KM = 0.35
ASSET_DEFAULTS_LINE_C_NF_PER_KM = 0.0
ASSET_DEFAULTS_LINE_MAX_I_KA = 0.6
