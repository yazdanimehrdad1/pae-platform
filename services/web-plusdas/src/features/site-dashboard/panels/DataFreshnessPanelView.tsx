import { useQueries } from "@tanstack/react-query";
import { historianApi } from "@/api/historian";
import type { DataFreshnessPanel } from "@/api/types/siteDashboards";
import { Badge } from "@/components/ui/badge";
import { formatDuration, formatSiteTime } from "@/shared/lib/siteTime";
import { dashboardQueryKey, useDashboardView } from "../context";
import { PanelMessage } from "./PanelMessage";

// When each device was last read: the newest of its points' latest stored readings (the same
// request and cache as the latest-values table), marked stale once older than stale_after_seconds.
// Stale devices first, then the oldest reading first.
export function DataFreshnessPanelView({ panel }: { panel: DataFreshnessPanel }) {
  const { siteId, devices, refetchInterval, timeZone } = useDashboardView();
  const chosen = panel.device_ids ?? [];
  const shown = chosen.length === 0 ? devices : devices.filter(device => chosen.includes(device.deviceId));

  const results = useQueries({
    queries: shown.map(device => ({
      queryKey: [...dashboardQueryKey(siteId), "latest", device.deviceId],
      queryFn: () => historianApi.getLatestReadings(siteId, String(device.deviceId)),
      refetchInterval,
      refetchOnWindowFocus: false,
    })),
  });

  if (shown.length === 0) return <PanelMessage>No devices on this site.</PanelMessage>;
  if (results.some(result => result.isLoading)) return <PanelMessage>Loading…</PanelMessage>;
  if (results.every(result => result.isError)) return <PanelMessage tone="error">Could not load the latest readings.</PanelMessage>;

  const now = Date.now();
  const staleAfterMs = panel.stale_after_seconds * 1000;
  const rows = shown.map((device, index) => {
    const times = Object.values(results[index]?.data?.readings ?? {})
      .map(reading => (reading.time ? new Date(reading.time).getTime() : Number.NaN))
      .filter(Number.isFinite);
    const lastRead = times.length > 0 ? Math.max(...times) : null;
    return {
      deviceId: device.deviceId,
      name: device.deviceName,
      lastRead,
      failed: results[index]?.isError ?? false,
      stale: lastRead === null || now - lastRead > staleAfterMs,
    };
  }).sort((left, right) => Number(right.stale) - Number(left.stale) || (left.lastRead ?? 0) - (right.lastRead ?? 0));

  return (
    <ul className="h-full space-y-1 overflow-auto pr-1">
      {rows.map(row => (
        <li key={row.deviceId} className="flex items-center gap-2 rounded-md border px-2 py-1.5 text-sm">
          <span className="min-w-0 flex-1 truncate font-medium">{row.name}</span>
          <span className="shrink-0 text-xs text-muted-foreground" title={row.lastRead === null ? undefined : formatSiteTime(row.lastRead, timeZone, { withDate: true })}>
            {row.failed ? "could not load" : row.lastRead === null ? "never read" : `${formatDuration(now - row.lastRead)} ago`}
          </span>
          {row.stale
            ? <Badge variant="destructive" className="shrink-0">Stale</Badge>
            : <Badge variant="outline" className="shrink-0">Fresh</Badge>}
        </li>
      ))}
    </ul>
  );
}
