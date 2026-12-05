"""Unit tests for Modbus error translation (helpers.modbus.errors).

Invariant guarded: a timeout is reported with the timeout the request actually used (a
device's own), falling back to MODBUS_TIMEOUT_S only when none was given.
"""

from config import settings
from helpers.modbus import translate_modbus_error


class TestTimeoutMessage:
    def test_the_timeout_used_is_reported(self):
        status_code, message = translate_modbus_error(TimeoutError(), timeout=1.5)

        assert status_code == 504
        assert message == "Request timed out after 1.5s"

    def test_without_a_timeout_the_setting_is_reported(self):
        _, message = translate_modbus_error(TimeoutError())

        assert message == f"Request timed out after {settings.modbus_timeout_s}s"
