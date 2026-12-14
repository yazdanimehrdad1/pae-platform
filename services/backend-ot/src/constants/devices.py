"""Fixed values of devices and their points."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from schemas.api_models.types import DataType

# One label of a device's hostname: letters, digits, '-' and '_' (Docker names), not starting or
# ending with '-'. A device host is an IP address or labels joined by '.'.
DEVICE_HOST_LABEL_PATTERN = re.compile(r"^(?!-)[A-Za-z0-9_-]{1,63}(?<!-)$")

# Point data types whose value is a set of bits (one bit can be read on its own: a dashboard
# target, a virtual point's or an alarm's bit condition).
DEVICE_POINT_BIT_DATA_TYPE_PREFIXES = ("bitfield", "status_word")

# The data type a site profile's computed (PROFILE) point is stored with.
PROFILE_POINT_STORED_DATA_TYPE: DataType = "float32"

# Device types a PV array config can belong to.
PV_ARRAY_DEVICE_TYPES = frozenset({"PV", "INVERTER"})
