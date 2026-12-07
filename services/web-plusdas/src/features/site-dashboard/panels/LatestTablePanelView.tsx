import { useMemo } from "react";
import { useQueries } from "@tanstack/react-query";
import { historianApi } from "@/api/historian";
import type { LatestTablePanel } from "@/api/types/siteDashboards";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { decodeBit } from "@/shared/lib/discretePoints";
import { formatSiteTime } from "@/shared/lib/siteTime";
import { dashboardQueryKey, useDashboardView } from "../context";
import { formatStatValue } from "@/shared/lib/format";
import { describeTarget, targetSelectionId } from "../lib/targets";
import { PanelMessage } from "./PanelMessage";

// The newest stored reading of each point (one request per device), refreshed with the dashboard.
// An enum shows its label, a bit 0/1.
export function LatestTablePanelView({ panel }: { panel: LatestTablePanel }) {
  const { siteId, devices, formerDevices, refetchInterval, timeZone } = useDashboardView();

  const deviceIds = useMemo(() => {
    const ids = new Set<number>();
    for (const target of panel.targets) {
      const device = devices.find(candidate => candidate.points.some(point => point.id === target.point_id));
      if (device) ids.add(device.deviceId);
    }
    return [...ids].sort((a, b) => a - b);
  }, [panel.targets, devices]);

  const results = useQueries({
    queries: deviceIds.map(deviceId => ({
      queryKey: [...dashboardQueryKey(siteId), "latest", deviceId],
      queryFn: () => historianApi.getLatestReadings(siteId, String(deviceId)),
      refetchInterval,
      refetchOnWindowFocus: false,
    })),
  });

  if (results.some(result => result.isLoading)) return <PanelMessage>Loading…</PanelMessage>;
  if (results.length > 0 && results.every(result => result.isError)) {
    return <PanelMessage tone="error">Could not load the latest readings.</PanelMessage>;
  }

  const readingOf = (pointId: number) => {
    for (const result of results) {
      const reading = result.data?.readings?.[String(pointId)];
      if (reading) return reading;
    }
    return null;
  };

  return (
    <div className="h-full overflow-auto">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Point</TableHead>
            {(panel.show_device ?? true) && <TableHead>Device</TableHead>}
            <TableHead className="text-right">Value</TableHead>
            {(panel.show_time ?? true) && <TableHead className="text-right">Time</TableHead>}
          </TableRow>
        </TableHeader>
        <TableBody>
          {panel.targets.map(target => {
            const info = describeTarget(target, devices, formerDevices);
            const reading = readingOf(target.point_id);
            const rawValue = reading?.value ?? null;
            let shown: string;
            if (rawValue === null) shown = "—";
            else if (target.bit != null) shown = String(decodeBit(rawValue, target.bit));
            else if (typeof reading?.translated_value === "string") shown = reading.translated_value;
            else shown = formatStatValue(rawValue);
            const unit = target.bit == null && typeof reading?.translated_value !== "string" ? info.unit : null;
            const pointName = (panel.show_device ?? true) ? info.shortLabel : info.label;
            return (
              <TableRow key={targetSelectionId(target)} className={info.found ? undefined : "text-muted-foreground"}>
                <TableCell className="py-1.5">{info.found ? pointName : `${pointName} (removed)`}</TableCell>
                {(panel.show_device ?? true) && <TableCell className="py-1.5 text-muted-foreground">{info.deviceName ?? "—"}</TableCell>}
                <TableCell className="py-1.5 text-right tabular-nums">
                  {shown}{unit && rawValue !== null ? <span className="ml-1 text-muted-foreground">{unit}</span> : null}
                </TableCell>
                {(panel.show_time ?? true) && (
                  <TableCell className="py-1.5 text-right text-xs text-muted-foreground">
                    {reading?.time ? formatSiteTime(reading.time, timeZone, { withDate: true }) : "—"}
                  </TableCell>
                )}
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
    </div>
  );
}
