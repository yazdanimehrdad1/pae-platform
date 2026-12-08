import { useQuery } from "@tanstack/react-query";
import { alarmsApi } from "@/api/alarms";
import type { AlarmsPanel } from "@/api/types/siteDashboards";
import { Badge } from "@/components/ui/badge";
import { SeverityIndicator } from "@/shared/components/SeverityIndicator";
import { SEVERITIES_HIGH_FIRST } from "@/shared/lib/alarmSeverity";
import { formatDuration, formatSiteTime } from "@/shared/lib/siteTime";
import { dashboardQueryKey, useDashboardView } from "../context";
import { PanelMessage } from "./PanelMessage";

// The site's alarm events from the alarms snapshot: active ones (worst first, then newest), and
// optionally those cleared in the last hours. Filtered by severity and device.
export function AlarmsPanelView({ panel }: { panel: AlarmsPanel }) {
  const { siteId, devices, refetchInterval, timeZone } = useDashboardView();
  const { data, isLoading, isError } = useQuery({
    queryKey: [...dashboardQueryKey(siteId), "alarms"],
    queryFn: () => alarmsApi.getSnapshot(siteId),
    refetchInterval,
    refetchOnWindowFocus: false,
  });

  if (isLoading) return <PanelMessage>Loading…</PanelMessage>;
  if (isError || !data) return <PanelMessage tone="error">Could not load the alarms.</PanelMessage>;

  const deviceIds = panel.device_ids ?? [];
  const names = new Map(data.definitions.map(definition => [definition.id, definition.name]));
  const now = new Date(data.now).getTime();
  const events = data.events
    .filter(event => !panel.severity || event.severity === panel.severity)
    .filter(event => deviceIds.length === 0 || (event.device_id != null && deviceIds.includes(event.device_id)))
    .filter(event => (panel.show_recent ?? true) || !event.cleared_at)
    .sort((left, right) =>
      Number(!!left.cleared_at) - Number(!!right.cleared_at)
      || SEVERITIES_HIGH_FIRST.indexOf(left.severity) - SEVERITIES_HIGH_FIRST.indexOf(right.severity)
      || new Date(right.raised_at).getTime() - new Date(left.raised_at).getTime());

  if (events.length === 0) {
    return <PanelMessage>{panel.show_recent ?? true ? "No active or recent alarms." : "No active alarms."}</PanelMessage>;
  }

  const deviceName = (deviceId: number | null | undefined) =>
    deviceId == null ? null : devices.find(device => device.deviceId === deviceId)?.deviceName ?? `Device ${deviceId}`;

  return (
    <ul className="h-full space-y-1 overflow-auto pr-1">
      {events.map(event => {
        const active = !event.cleared_at;
        const device = deviceName(event.device_id);
        return (
          <li key={event.id} className={`flex flex-wrap items-center gap-x-3 gap-y-0.5 rounded-md border px-2 py-1.5 text-sm ${active ? "" : "opacity-60"}`}>
            <SeverityIndicator severity={event.severity} showLabel={false} />
            <span className="min-w-0 flex-1 truncate font-medium" title={event.message}>
              {names.get(event.definition_id) ?? event.message}
              {device && <span className="ml-2 font-normal text-muted-foreground">{device}</span>}
            </span>
            {active
              ? <Badge variant="destructive" className="shrink-0">Active · {formatDuration(now - new Date(event.raised_at).getTime())}</Badge>
              : <Badge variant="outline" className="shrink-0">Cleared</Badge>}
            <span className="shrink-0 text-xs text-muted-foreground">{formatSiteTime(event.raised_at, timeZone, { withDate: true })}</span>
          </li>
        );
      })}
    </ul>
  );
}
