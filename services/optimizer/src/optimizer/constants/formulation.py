"""The formulation pages: how numbers are written inside expressions."""

# Below this, 4 decimals would round a real value (a tie-break cost) to 0: use 3 significant
# figures in scientific form instead.
FORMULATION_SMALL_NUMBER = 1e-3
# Decimals for an ordinary value (640.2, 0.152); trailing zeros are dropped.
FORMULATION_DECIMALS = 4
# Significant figures for a value below FORMULATION_SMALL_NUMBER (1e-06).
FORMULATION_SMALL_SIGNIFICANT_FIGURES = 3

# The optimality check: HiGHS's tolerances are 1e-7 on the problem it scales; on the unscaled
# problem its residuals can be a little larger, so the page passes them up to 1e-6.
# Relative gap between the primal objective and the dual bound.
FORMULATION_OPTIMALITY_GAP_LIMIT = 1e-6
# Largest constraint violation (kW, kWh) and largest violation of the optimality conditions.
FORMULATION_INFEASIBILITY_LIMIT = 1e-6
