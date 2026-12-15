"""Fixed values of a device's NATIVE points as CSV (helpers/device_points/points_csv*.py).

The columns themselves are the format, built in helpers/device_points/points_csv.py.
"""

# Largest import body the route accepts, in bytes; a bigger file is refused before parsing.
POINTS_CSV_MAX_UPLOAD_BYTES = 1_000_000
# Most point rows one import file may hold.
POINTS_CSV_MAX_ROWS = 2000

# Cell limits: the last register address, and the longest point name and unit.
POINTS_CSV_MAX_REGISTER_ADDRESS = 65535
POINTS_CSV_MAX_NAME_LENGTH = 255
POINTS_CSV_MAX_UNIT_LENGTH = 50

# Values the Byte Order and Word Order columns accept.
POINTS_CSV_BYTE_ORDERS = ("big", "little")
POINTS_CSV_WORD_ORDERS = ("msw_first", "lsw_first")
# Values the Record column accepts (lower-cased first), and what each means.
POINTS_CSV_RECORD_VALUES = {
    "yes": True,
    "no": False,
    "true": True,
    "false": False,
    "1": True,
    "0": False,
}
# Separates the entries of the "Enum / Bit Labels" column: "0=OFF; 3=RUNNING".
POINTS_CSV_LABEL_SEPARATOR = "; "
