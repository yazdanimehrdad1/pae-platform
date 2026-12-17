// Merges the audit logs of several services (each paged newest first) into one list, newest first.
// A service with older pages still to load sets a boundary: its oldest loaded event. Below the
// highest such boundary another service's events could still be missing, so they wait there until
// "Older" loads the next page of the services at that boundary.

export interface MergeableAuditEvent {
  id: number;
  occurred_at: string;
  source: string;
}

export interface AuditSourceState<Event extends MergeableAuditEvent> {
  events: Event[]; // every page loaded so far, newest first
  hasMore: boolean; // older pages remain
}

export interface MergedAuditEvents<Event extends MergeableAuditEvent> {
  rows: Event[];
  // The sources (indexes into the input) to load the next page of for "Older"; empty = all shown.
  sourcesToLoad: number[];
}

const timeOf = (event: MergeableAuditEvent) => Date.parse(event.occurred_at);

const newestFirst = (left: MergeableAuditEvent, right: MergeableAuditEvent) =>
  timeOf(right) - timeOf(left) || left.source.localeCompare(right.source) || right.id - left.id;

export function mergeAuditEvents<Event extends MergeableAuditEvent>(
  sources: AuditSourceState<Event>[],
): MergedAuditEvents<Event> {
  // Each source with more to load: the time of its oldest loaded event (none loaded: everything waits).
  const boundaries = sources.map(source => {
    if (!source.hasMore) return -Infinity;
    const oldest = source.events[source.events.length - 1];
    return oldest === undefined ? Infinity : timeOf(oldest);
  });
  const cutoff = Math.max(-Infinity, ...boundaries);
  const rows = sources
    .flatMap(source => source.events)
    .filter(event => timeOf(event) >= cutoff)
    .sort(newestFirst);
  const sourcesToLoad = cutoff === -Infinity
    ? []
    : boundaries.flatMap((boundary, index) => (boundary === cutoff ? [index] : []));
  return { rows, sourcesToLoad };
}
