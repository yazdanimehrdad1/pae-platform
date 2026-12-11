import { useQuery } from "@tanstack/react-query";
import { getErrorMessage } from "@/api/client";
import { edgeCollectorsApi } from "@/api/edgeCollectors";
import type { EdgeCollector } from "@/api/types/edgeCollectors";
import { EDGE_COLLECTOR_REFRESH_MS } from "@/shared/config/polling";
import { formatDateTimeOrNever } from "@/shared/lib/format";
import { DEVICE_READING_LABELS, type DeviceReading, deviceHealthOf, devicesOnBox } from "../lib/edgeCollectors";

const READING_CLASSES: Record<DeviceReading, string> = {
  ok: "text-emerald-600 dark:text-emerald-400",
  partial: "text-amber-600 dark:text-amber-400",
  failing: "text-destructive",
  stale: "text-muted-foreground",
  not_reported: "text-muted-foreground",
};

/** The devices and points the site's box reads, and how it last read each device. */
export function EdgeDevicesOnBox({ collector }: { collector: EdgeCollector }) {
  const plan = useQuery({
    queryKey: ["edge-collector-plan", collector.site_id, collector.current_fingerprint],
    queryFn: () => edgeCollectorsApi.pollPlan(collector.site_id),
    refetchInterval: EDGE_COLLECTOR_REFRESH_MS,
  });

  if (plan.isError) return <p className="text-sm text-destructive">{getErrorMessage(plan.error)}</p>;
  if (!plan.data) return <p className="text-sm text-muted-foreground">Loading the devices…</p>;
  const devices = devicesOnBox(plan.data, deviceHealthOf(collector), new Date());
  const pointsByDevice = new Map(plan.data.devices.map(device => [device.device_id, device.points]));

  return (
    <div className="space-y-2" data-testid="edge-devices">
      <p className="text-sm font-medium">Devices on the box</p>
      {devices.length === 0 ? (
        <p className="text-sm text-muted-foreground">Nothing to read: no device with polling on and points.</p>
      ) : (
        <ul className="space-y-2 max-h-64 overflow-y-auto">
          {devices.map(device => (
            <li key={device.deviceId} className="rounded-md border p-2 text-sm">
              <div className="flex flex-wrap items-baseline justify-between gap-x-3">
                <span className="font-medium">{device.name}</span>
                <span className={READING_CLASSES[device.reading]}>{DEVICE_READING_LABELS[device.reading]}</span>
              </div>
              <div className="text-xs text-muted-foreground">
                {device.address} · {device.pointCount} point(s) · last good read {formatDateTimeOrNever(device.lastOkAt)}
              </div>
              {device.error && device.reading !== "ok" && (
                <div className="text-xs text-destructive break-words">{device.error}</div>
              )}
              <details className="text-xs mt-1">
                <summary className="cursor-pointer text-muted-foreground">Points</summary>
                <ul className="mt-1 grid grid-cols-1 sm:grid-cols-2 gap-x-3">
                  {(pointsByDevice.get(device.deviceId) ?? []).map(point => (
                    <li key={point.device_point_id}>
                      {point.name} <span className="text-muted-foreground">@{point.address}</span>
                    </li>
                  ))}
                </ul>
              </details>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
