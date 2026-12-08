// Chart times are in the display zone: the site's, or the user's own (useDisplayTimeZone).

const DAY_MS = 24 * 3_600_000;

/** A tooltip or laptop tick: date and time, the date alone for windows of 30 days or more. */
export function formatTimestamp(timestamp: number, spanMs: number, timeZone: string): string {
  const date = new Date(timestamp);
  const time = date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', timeZone });
  if (spanMs >= 30 * DAY_MS) return date.toLocaleDateString([], { month: 'short', day: 'numeric', timeZone });
  return date.toLocaleDateString([], { month: 'short', day: 'numeric', timeZone }) + ' ' + time;
}

/** Time-axis ticks on a phone: a narrow chart fits a few short labels, so the time alone within two
 * days and the date alone beyond (the tooltip still shows both). */
export function formatPhoneTick(timestamp: number, spanMs: number, timeZone: string): string {
  const date = new Date(timestamp);
  if (spanMs < 2 * DAY_MS) return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', timeZone });
  return date.toLocaleDateString([], { month: 'short', day: 'numeric', timeZone });
}
