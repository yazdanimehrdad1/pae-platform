"""
Unit tests for register decoding in helpers.modbus.modbus_data_mapping.

Guards the invariant that the `DataType` Literal accepted by the API and the decode
branches in `_decode_modbus_point_value` cannot drift apart. Drift is silent in
production: an unsupported data_type decodes to BAD_DATA_TYPE, stores a null reading
every poll, and the endpoint hides it via response_model_exclude_none.

Also: only NATIVE points are decoded from the register map. STANDARDIZED and VIRTUAL points are
derived from stored readings, never from registers. A NATIVE point with record_enabled = false is
not stored either; a point whose flag is unset (an unsaved row, before the column default applies)
is. The poller passes API point models, other callers ORM rows: both decode the same.
"""

from datetime import UTC, datetime

import pytest

from helpers.modbus.modbus_data_mapping import (
    _decode_modbus_point_value,
    map_modbus_data_to_device_points,
)
from schemas.api_models import DevicePointResponse
from schemas.api_models.types import SUPPORTED_DATA_TYPES
from schemas.db_models.orm_models import DevicePoint
from schemas.internal_models import RegisterMap
from unit.data_type_fixtures import REGISTERS_FOR_TYPE

NOW = datetime(2026, 9, 27, 10, 0, 0, tzinfo=UTC)


def point(point_id: int, category: str, record_enabled: bool | None = None) -> DevicePoint:
    return DevicePoint(
        id=point_id, site_id=1, device_id=1, name=f"p{point_id}", address=0, size=1,
        data_type="uint16", category=category, record_enabled=record_enabled,
    )


class TestOnlyNativePointsAreDecoded:
    @pytest.mark.parametrize("category", ["STANDARDIZED", "VIRTUAL"])
    def test_derived_point_gets_no_reading_from_the_register_map(self, category: str):
        readings = map_modbus_data_to_device_points(
            timestamp_dt=NOW,
            device_points_list=[point(1, "NATIVE"), point(2, category)],
            register_map=RegisterMap(values={0: 42}),
        )
        assert [(reading.device_point_id, reading.derived_value) for reading in readings] == [(1, 42.0)]


class TestOnlyRecordedPointsAreStored:
    def test_a_point_that_is_not_recorded_gets_no_reading(self):
        readings = map_modbus_data_to_device_points(
            timestamp_dt=NOW,
            device_points_list=[
                point(1, "NATIVE", record_enabled=True),
                point(2, "NATIVE", record_enabled=False),
                point(3, "NATIVE"),
            ],
            register_map=RegisterMap(values={0: 42}),
        )
        assert [reading.device_point_id for reading in readings] == [1, 3]


class TestApiPointModelsDecodeLikeOrmRows:
    def test_a_point_response_decodes_like_the_row(self):
        api_point = DevicePointResponse(
            id=1, site_id=1, device_id=1, name="p1", address=0, size=1, data_type="uint16",
            category="NATIVE", record_enabled=True,
        )
        register_map = RegisterMap(values={0: 42})

        from_api = map_modbus_data_to_device_points(NOW, [api_point], register_map)
        from_row = map_modbus_data_to_device_points(NOW, [point(1, "NATIVE", record_enabled=True)], register_map)

        assert [(r.device_point_id, r.derived_value) for r in from_api] == [
            (r.device_point_id, r.derived_value) for r in from_row
        ] == [(1, 42.0)]


class TestDataTypeDecoding:
    def test_every_supported_type_has_a_register_width(self):
        """REGISTERS_FOR_TYPE must cover the Literal, or the test below silently skips."""
        assert set(REGISTERS_FOR_TYPE) == set(SUPPORTED_DATA_TYPES)

    @pytest.mark.parametrize("data_type", sorted(SUPPORTED_DATA_TYPES))
    def test_supported_type_decodes(self, data_type: str):
        """Every type the API accepts must decode, or points using it store nulls forever."""
        result = _decode_modbus_point_value(
            register_values=[1] * REGISTERS_FOR_TYPE[data_type],
            data_type=data_type,
        )
        assert result.success is True, f"{data_type}: {result.quality} — {result.reason}"
        assert result.value is not None

    @pytest.mark.parametrize("data_type", ["enum", "bitfield", "status_word", "int24", ""])
    def test_unsupported_type_is_rejected_by_decoder(self, data_type: str):
        """Bare enum/bitfield/status_word were replaced by width-suffixed variants."""
        result = _decode_modbus_point_value(register_values=[1], data_type=data_type)
        assert result.success is False
        assert result.quality == "BAD_DATA_TYPE"
