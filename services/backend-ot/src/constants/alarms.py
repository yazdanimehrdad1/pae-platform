"""Fixed values of system alarms (schemas/api_models/alarms.py, helpers/alarms/)."""

# How many alarms a site can have enabled. An enabled alarm is evaluated and shown in Active alarms;
# a disabled one is neither.
ALARM_MAX_ENABLED_PER_SITE = 20

# An alarm's name: a code-like identifier (letters, digits, '_', not starting with a digit).
ALARM_NAME_PATTERN = r"^[A-Za-z_][A-Za-z0-9_]*$"
ALARM_NAME_MAX_LENGTH = 150

# Cleared alarms stay in the alarms page snapshot (and its log) this long, like the UI's "cleared in
# last 6 h".
ALARM_RECENT_CLEARED_WINDOW_HOURS = 6
