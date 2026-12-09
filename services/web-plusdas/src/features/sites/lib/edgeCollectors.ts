import type { EdgeCollector } from "@/api/types/edgeCollectors";

// How a paired edge collector is doing, from what it last reported to the cloud.

/** The box checks its plan every few minutes, so this long without a call means it is offline. */
export const EDGE_OFFLINE_AFTER_MS = 15 * 60 * 1000;

export type EdgeConnection = "never" | "online" | "offline";

export const EDGE_CONNECTION_LABELS: Record<EdgeConnection, string> = {
  never: "Never connected",
  online: "Online",
  offline: "Offline",
};

export function edgeConnection(collector: EdgeCollector, now: Date): EdgeConnection {
  if (!collector.last_seen_at) return "never";
  return now.getTime() - new Date(collector.last_seen_at).getTime() > EDGE_OFFLINE_AFTER_MS ? "offline" : "online";
}

/** Whether the box works with the site's current point list (it fetches a new one on its next check). */
export function isPlanCurrent(collector: EdgeCollector): boolean {
  return collector.last_fingerprint === collector.current_fingerprint;
}
