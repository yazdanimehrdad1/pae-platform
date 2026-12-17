"""
Every fixed value of backend-ot: limits, sizes, durations, patterns and fixed texts.

One module per category, imported as `from constants.<category> import <NAME>`:

- modbus: the Modbus protocol and the poller
- live_stream: the live raw-register stream
- scheduler: the APScheduler engine and its job ids
- api_errors: the API's error bodies
- time_ranges: time zone shorthands and the time_range presets
- historian: reading, sampling (plot values) and exporting stored readings
- devices: devices and their points
- points_csv: a device's points as CSV (import and export)
- sites: site health, the single line diagram, unit conversion
- alarms, virtual_points, dashboards, reports, edge: those features
- auth: verifying bearer tokens, roles and permissions
- audit: the audit log of API changes
- network: hosts a user may point Modbus connections at

Rules:
- Never define a module-level constant anywhere else in src/. Values set per environment live in
  config.py (pydantic-settings), not here. A site's own values stay in its site profile package.
- A name starts with its feature (HISTORIAN_EXPORT_..., DASHBOARD_...) and says what it limits;
  each one has a comment saying what it is for.
- These modules import only the standard library (types used only in annotations come in under
  TYPE_CHECKING), so any module, schemas included, can import them without an import cycle.
"""
