import { useMemo } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { getErrorMessage } from "@/api/client";
import { historianApi } from "@/api/historian";
import type { HeatmapPanel } from "@/api/types/siteDashboards";
import { dashboardQueryKey, useDashboardView } from "../context";
import { formatStatValue } from "@/shared/lib/format";
import { describeTarget } from "../lib/targets";
import { seriesColor } from "@/shared/lib/chartPalette";
import { PanelMessage } from "./PanelMessage";

const HOURS = Array.from({ length: 24 }, (_, hour) => hour);

// One measured point's hourly averages, a row per local day and a column per hour of day, darker
// for higher values (between color_min and color_max, or the lowest and highest average). backend-ot
// averages every stored reading in the shown time zone; hours without readings stay empty.
export function HeatmapPanelView({ panel }: { panel: HeatmapPanel }) {
  const { siteId, range, timeZone, refetchInterval, devices, formerDevices } = useDashboardView();
  const [target] = panel.targets;
  const { data, isLoading, error } = useQuery({
    queryKey: [...dashboardQueryKey(siteId), "heatmap", target?.point_id, range, timeZone],
    queryFn: () => historianApi.getHeatmap({ siteId, pointId: target.point_id, timeRange: range, tz: timeZone }),
    enabled: !!target,
    refetchInterval,
    refetchOnWindowFocus: false,
    placeholderData: keepPreviousData,
  });

  const grid = useMemo(() => {
    const cells = data?.cells ?? [];
    const byDay = new Map<string, Map<number, { avg: number; count: number }>>();
    for (const cell of cells) {
      const hours = byDay.get(cell.day) ?? new Map();
      hours.set(cell.hour, { avg: cell.avg, count: cell.count });
      byDay.set(cell.day, hours);
    }
    const averages = cells.map(cell => cell.avg);
    return {
      days: [...byDay.keys()].sort(),
      byDay,
      low: panel.color_min ?? (averages.length ? Math.min(...averages) : 0),
      high: panel.color_max ?? (averages.length ? Math.max(...averages) : 0),
    };
  }, [data, panel.color_min, panel.color_max]);

  if (!target) return <PanelMessage>Pick a point.</PanelMessage>;
  if (isLoading) return <PanelMessage>Loading…</PanelMessage>;
  if (error && !data) return <PanelMessage tone="error">{getErrorMessage(error, "Could not load the heatmap.")}</PanelMessage>;
  if (grid.days.length === 0) return <PanelMessage>No readings in this time range.</PanelMessage>;

  const info = describeTarget(target, devices, formerDevices);
  const unit = panel.unit ?? info.unit;
  const color = target.color || seriesColor(0);
  const shade = (value: number) => {
    const span = grid.high - grid.low;
    const fraction = span > 0 ? Math.min(1, Math.max(0, (value - grid.low) / span)) : 1;
    return 0.08 + 0.92 * fraction;
  };

  return (
    <div className="flex h-full min-h-0 flex-col gap-1 text-[10px]">
      <div className="min-h-0 flex-1 overflow-auto">
        <div
          className="grid h-full gap-px"
          style={{
            gridTemplateColumns: "4.5rem repeat(24, minmax(0.75rem, 1fr))",
            gridTemplateRows: `auto repeat(${grid.days.length}, minmax(0.75rem, 1fr))`,
          }}
        >
          <span />
          {HOURS.map(hour => (
            <span key={hour} className="text-center text-muted-foreground">{hour % 3 === 0 ? hour : ""}</span>
          ))}
          {grid.days.map(day => (
            <HeatmapRow key={day} day={day} hours={grid.byDay.get(day)} color={color} shade={shade} decimals={panel.decimals} unit={unit} />
          ))}
        </div>
      </div>
      <div className="flex items-center justify-between gap-2 text-muted-foreground">
        <span className="truncate" title={info.label}>{info.label} · hourly average ({data?.tz})</span>
        <span className="flex shrink-0 items-center gap-1">
          {formatStatValue(grid.low, panel.decimals)}
          <span className="h-2 w-16 rounded-sm" style={{ background: `linear-gradient(to right, ${color}14, ${color})` }} />
          {formatStatValue(grid.high, panel.decimals)}{unit ? ` ${unit}` : ""}
        </span>
      </div>
    </div>
  );
}

function HeatmapRow({ day, hours, color, shade, decimals, unit }: {
  day: string; hours: Map<number, { avg: number; count: number }> | undefined; color: string;
  shade: (value: number) => number; decimals: number | null | undefined; unit: string | null;
}) {
  return (
    <>
      <span className="self-center truncate pr-1 text-right tabular-nums text-muted-foreground">{day}</span>
      {HOURS.map(hour => {
        const cell = hours?.get(hour);
        return (
          <span
            key={hour}
            className="min-h-3 rounded-[2px] bg-muted/40"
            style={cell ? { backgroundColor: color, opacity: shade(cell.avg) } : undefined}
            title={cell ? `${day} ${String(hour).padStart(2, "0")}:00 · ${formatStatValue(cell.avg, decimals)}${unit ? ` ${unit}` : ""} (${cell.count} readings)` : `${day} ${String(hour).padStart(2, "0")}:00 · no readings`}
          />
        );
      })}
    </>
  );
}
