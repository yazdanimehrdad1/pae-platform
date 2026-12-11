// How often the pages poll the APIs, in ms, in one place. Each is the interval a page uses today;
// a new poll adds its own constant here.

/** Active alarms behind the sidebar badge and the alarm indicators. */
export const ACTIVE_ALARMS_POLL_MS = 10_000;
/** System alarms page: the snapshot and the event log. */
export const ALARMS_REFRESH_MS = 10_000;
/** System alarms page: the site's devices (also their stale time). */
export const ALARM_DEVICES_REFRESH_MS = 60_000;
/** Edge collector dialog: the box's status (it reports every minute). */
export const EDGE_COLLECTOR_REFRESH_MS = 30_000;
/** Historian charts with Auto refresh on (off by default). */
export const HISTORIAN_AUTO_REFRESH_MS = 60_000;
/** Reports: while a run is queued or generating. */
export const REPORT_PENDING_POLL_MS = 2000;
/** Reports: the run and schedule lists otherwise (only while the tab is visible). */
export const REPORT_IDLE_POLL_MS = 30_000;
/** Simulation page: run status, devices and the latest snapshot. */
export const SIMULATION_STATUS_POLL_MS = 2000;
/** Simulation page: a device's history chart. */
export const SIMULATION_HISTORY_POLL_MS = 5000;
/** Sites page: each site's health counts and stats. */
export const SITE_STATS_REFRESH_MS = 4 * 60_000;
/** Single-line diagram: the live values in the info boxes. */
export const SLD_VALUES_REFRESH_MS = 10_000;
