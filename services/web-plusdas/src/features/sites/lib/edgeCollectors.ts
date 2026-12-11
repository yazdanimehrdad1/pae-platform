import type { EdgeCollector, EdgeDeviceHealth, EdgeDeviceReadState, EdgePollPlan } from "@/api/types/edgeCollectors";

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

/** The box reports every minute; a report older than this is out of date (box offline or restarting). */
export const EDGE_STATUS_STALE_AFTER_MS = 5 * 60 * 1000;

/** How a device reads on the box: what it reported, or why there is nothing to show. */
export type DeviceReading = EdgeDeviceReadState | "stale" | "not_reported";

export const DEVICE_READING_LABELS: Record<DeviceReading, string> = {
  ok: "Reading",
  partial: "Partly reading",
  failing: "Not reading",
  stale: "No recent report",
  not_reported: "Not reported yet",
};

export interface DeviceOnBox {
  deviceId: number;
  name: string;
  address: string;
  pointCount: number;
  reading: DeviceReading;
  lastOkAt: string | null;
  error: string | null;
}

/** What the box reported per device (devices has a server default, so it may be absent in the type). */
export function deviceHealthOf(collector: EdgeCollector): EdgeDeviceHealth[] {
  return collector.devices ?? [];
}

/** Every device of the box's plan with how the box last read it, in plan order. */
export function devicesOnBox(plan: EdgePollPlan, health: EdgeDeviceHealth[], now: Date): DeviceOnBox[] {
  const healthById = new Map(health.map(entry => [entry.device_id, entry]));
  return plan.devices.map(device => {
    const reported = healthById.get(device.device_id);
    const stale = reported !== undefined && now.getTime() - new Date(reported.reported_at).getTime() > EDGE_STATUS_STALE_AFTER_MS;
    return {
      deviceId: device.device_id,
      name: device.name,
      address: `${device.host}:${device.port} (unit ${device.server_address})`,
      pointCount: device.points.length,
      reading: reported === undefined ? "not_reported" : stale ? "stale" : reported.state,
      lastOkAt: reported?.last_ok_at ?? null,
      error: reported?.error ?? null,
    };
  });
}
