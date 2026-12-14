"""Models of the edge module (src/edge/): the poll plan, readings uploads, and box pairing."""

from schemas.edge.collectors import (
    EdgeCollectorResponse,
    EdgeCollectorSettings,
    EdgeCollectorTokenResponse,
)
from schemas.edge.device_status import (
    EdgeDeviceHealth,
    EdgeDeviceReadState,
    EdgeDeviceStatus,
    EdgeStatusReport,
    EdgeStatusResult,
)
from schemas.edge.poll_plan import (
    FINGERPRINT_DESCRIPTION,
    EdgeFingerprintResponse,
    EdgePollDevice,
    EdgePollPlan,
    EdgePollPoint,
)
from schemas.edge.readings_upload import (
    EdgeDeviceBatch,
    EdgePointValue,
    EdgeReadingsResult,
    EdgeReadingsUpload,
)

__all__ = [
    "FINGERPRINT_DESCRIPTION",
    "EdgeCollectorResponse",
    "EdgeCollectorSettings",
    "EdgeCollectorTokenResponse",
    "EdgeDeviceBatch",
    "EdgeDeviceHealth",
    "EdgeDeviceReadState",
    "EdgeDeviceStatus",
    "EdgeFingerprintResponse",
    "EdgePointValue",
    "EdgePollDevice",
    "EdgePollPlan",
    "EdgePollPoint",
    "EdgeReadingsResult",
    "EdgeReadingsUpload",
    "EdgeStatusReport",
    "EdgeStatusResult",
]
