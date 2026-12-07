import { useMemo } from "react";
import { keepPreviousData, useQueries } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { historianApi } from "@/api/historian";
import type { TablePanel } from "@/api/types/siteDashboards";
import { Button } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { decodeBit, decodeEnum } from "@/shared/lib/discretePoints";
import { formatSiteTime } from "@/shared/lib/siteTime";
import { dashboardQueryKey, useDashboardView } from "../context";
import { formatStatValue } from "@/shared/lib/format";
import { describeTarget, targetSelectionId } from "../lib/targets";
import { PanelMessage } from "./PanelMessage";

// Rows drawn on screen; the CSV download has every row. Drawing tens of thousands of rows would
// freeze the page.
const SHOWN_ROWS = 500;

interface Column {
  key: string;
  label: string;
  unit: string | null;
  /** A reading as the table shows it: an enum's label, a bit's 0/1, else the number. */
  show: (value: number) => string;
}

// Every stored reading of its points over the time range (the newest max_rows per point, one request
// per device), a row per reading time and a column per point; a point without a reading at that time
// has an empty cell. Download CSV writes all rows with UTC ISO times.
export function TablePanelView({ panel }: { panel: TablePanel }) {
  const { siteId, devices, formerDevices, range, refetchInterval, timeZone } = useDashboardView();

  const groups = useMemo(() => {
    const byDevice = new Map<number, number[]>();
    for (const target of panel.targets) {
      const device = devices.find(candidate => candidate.points.some(point => point.id === target.point_id));
      if (!device) continue;
      const points = byDevice.get(device.deviceId) ?? [];
      if (!points.includes(target.point_id)) byDevice.set(device.deviceId, [...points, target.point_id].sort((a, b) => a - b));
    }
    return [...byDevice.entries()].map(([deviceId, pointIds]) => ({ deviceId, pointIds }));
  }, [panel.targets, devices]);

  const results = useQueries({
    queries: groups.map(({ deviceId, pointIds }) => ({
      queryKey: [...dashboardQueryKey(siteId), "table", deviceId, pointIds.join(","), range, panel.max_rows],
      queryFn: () => historianApi.getDevicePointReadings({
        siteId, deviceId: String(deviceId), pointIds: pointIds.map(String), timeRange: range, limit: panel.max_rows,
      }),
      refetchInterval,
      refetchOnWindowFocus: false,
      placeholderData: keepPreviousData,
    })),
  });
  const dataVersion = results.map(result => result.dataUpdatedAt).join(",");

  const { columns, rows } = useMemo(() => {
    const tableColumns: Column[] = panel.targets.map(target => {
      const info = describeTarget(target, devices, formerDevices);
      const point = devices.flatMap(device => device.points).find(candidate => candidate.id === target.point_id);
      const show = (value: number) => {
        if (target.bit != null) return String(decodeBit(value, target.bit));
        if (point?.enum_detail && Object.keys(point.enum_detail).length > 0) return decodeEnum(value, point.enum_detail);
        return formatStatValue(value);
      };
      return { key: targetSelectionId(target), label: info.label, unit: target.bit == null ? info.unit : null, show };
    });
    const byTime = new Map<number, Map<string, number>>();
    panel.targets.forEach((target, index) => {
      const groupIndex = groups.findIndex(group => group.pointIds.includes(target.point_id));
      const readings = results[groupIndex]?.data?.readings?.[String(target.point_id)]?.timeseries ?? [];
      for (const reading of readings) {
        if (reading.value == null) continue;
        const time = new Date(reading.time).getTime();
        const row = byTime.get(time) ?? new Map<string, number>();
        row.set(tableColumns[index].key, reading.value);
        byTime.set(time, row);
      }
    });
    const newestFirst = panel.newest_first ?? true;
    const tableRows = [...byTime.entries()]
      .sort(([left], [right]) => (newestFirst ? right - left : left - right))
      .map(([time, values]) => ({ time, values }));
    return { columns: tableColumns, rows: tableRows };
    // Keyed on dataVersion: the query result arrays are new objects on every render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dataVersion, panel.targets, panel.newest_first, groups, devices, formerDevices]);

  if (results.some(result => result.isLoading)) return <PanelMessage>Loading…</PanelMessage>;
  if (results.length > 0 && results.every(result => result.isError)) return <PanelMessage tone="error">Could not load the readings.</PanelMessage>;
  if (rows.length === 0) return <PanelMessage>No readings in this time range.</PanelMessage>;

  const download = () => {
    const header = ["time", ...columns.map(column => (column.unit ? `${column.label} (${column.unit})` : column.label))];
    const lines = [header, ...rows.map(row => [
      new Date(row.time).toISOString(),
      ...columns.map(column => {
        const value = row.values.get(column.key);
        return value === undefined ? "" : column.show(value);
      }),
    ])].map(cells => cells.map(csvCell).join(","));
    const url = URL.createObjectURL(new Blob([`${lines.join("\n")}\n`], { type: "text/csv" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = `${panel.title || panel.id}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="flex h-full min-h-0 flex-col gap-1">
      <div className="flex items-center justify-between gap-2 text-xs text-muted-foreground">
        <span>{rows.length > SHOWN_ROWS ? `Showing ${SHOWN_ROWS} of ${rows.length} rows` : `${rows.length} rows`}</span>
        <Button variant="ghost" size="sm" className="h-7 gap-1 px-2" onClick={download}>
          <Download className="h-3.5 w-3.5" /> CSV
        </Button>
      </div>
      <div className="min-h-0 flex-1 overflow-auto">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Time</TableHead>
              {columns.map(column => (
                <TableHead key={column.key} className="text-right" title={column.label}>
                  {column.label}{column.unit ? <span className="ml-1 font-normal">({column.unit})</span> : null}
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.slice(0, SHOWN_ROWS).map(row => (
              <TableRow key={row.time}>
                <TableCell className="whitespace-nowrap py-1 text-xs text-muted-foreground">{formatSiteTime(row.time, timeZone, { withDate: true })}</TableCell>
                {columns.map(column => {
                  const value = row.values.get(column.key);
                  return <TableCell key={column.key} className="py-1 text-right tabular-nums">{value === undefined ? "" : column.show(value)}</TableCell>;
                })}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}

function csvCell(text: string): string {
  return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}
