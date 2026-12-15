"""Fixed values of virtual point definitions (schemas/api_models/virtual_points.py).

Alarm conditions use the same comparison and group models, so these limits apply to them too.
"""

# Operators that test one bit of a point (the BitOperator literal's values).
VIRTUAL_POINT_BIT_OPERATORS: tuple[str, ...] = ("bit_set", "bit_clear")

# Condition groups: a case's top-level group plus one nested level, each with at most this many
# conditions or groups.
VIRTUAL_POINT_MAX_CONDITION_GROUP_DEPTH = 2
VIRTUAL_POINT_MAX_ITEMS_PER_GROUP = 20
# Most cases a condition point may have.
VIRTUAL_POINT_MAX_CASES = 10
# Most input points one calculation (sum/avg/min/max) may read.
VIRTUAL_POINT_MAX_CALCULATION_INPUTS = 20
# Largest output state of a condition point (outputs are stored as an enum16 point).
VIRTUAL_POINT_MAX_CONDITION_OUTPUT_VALUE = 65535
