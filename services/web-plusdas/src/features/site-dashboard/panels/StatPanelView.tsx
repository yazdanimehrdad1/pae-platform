import { Line, LineChart, ResponsiveContainer, YAxis } from "recharts";
import type { StatPanel } from "@/api/types/siteDashboards";
import { useDashboardView } from "../context";
import { usePanelSeries } from "../hooks/usePanelSeries";
import { formatStatValue } from "@/shared/lib/format";
import { describeTarget, reduceSamples, targetSelectionId, thresholdColor } from "../lib/targets";
import { seriesColor } from "@/shared/lib/chartPalette";
import { PanelMessage } from "./PanelMessage";

const REDUCE_LABELS = { last: "Latest", min: "Min", max: "Max", avg: "Average" } as const;

// One big number per target (its series reduced over the time range), colored by the thresholds,
// with a small line of the series under it.
export function StatPanelView({ panel }: { panel: StatPanel }) {
  const { devices, formerDevices } = useDashboardView();
  const { samples, isLoading, isError } = usePanelSeries(panel.targets);
  const reduce = panel.reduce ?? "last";

  if (isLoading) return <PanelMessage>Loading…</PanelMessage>;
  if (isError && samples.size === 0) return <PanelMessage tone="error">Could not load the data.</PanelMessage>;

  return (
    <div className="grid h-full gap-2" style={{ gridTemplateColumns: `repeat(${Math.min(panel.targets.length, 3)}, minmax(0, 1fr))` }}>
      {panel.targets.map((target, index) => {
        const selectionId = targetSelectionId(target);
        const series = samples.get(selectionId) ?? [];
        const value = reduceSamples(series, reduce);
        const info = describeTarget(target, devices, formerDevices);
        const color = thresholdColor(value, panel.thresholds) ?? target.color ?? undefined;
        const unit = panel.unit ?? info.unit;
        return (
          <div key={selectionId} className="relative flex min-h-0 min-w-0 flex-col items-center justify-center overflow-hidden rounded-md">
            {(panel.show_sparkline ?? true) && series.length > 1 && (
              <div className="pointer-events-none absolute inset-x-0 bottom-0 h-1/2 opacity-30" aria-hidden>
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={series} margin={{ top: 0, right: 0, bottom: 0, left: 0 }}>
                    <YAxis hide domain={["auto", "auto"]} />
                    <Line dataKey="value" stroke={color ?? seriesColor(index)} dot={false} strokeWidth={1.5} isAnimationActive={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
            <div className="relative truncate text-3xl font-semibold tabular-nums" style={{ color }} title={value === null ? undefined : String(value)}>
              {formatStatValue(value, panel.decimals)}
              {unit && value !== null && <span className="ml-1 text-base font-normal text-muted-foreground">{unit}</span>}
            </div>
            <div className="relative max-w-full truncate text-xs text-muted-foreground" title={info.label}>
              {panel.targets.length > 1 || !panel.title ? info.label : REDUCE_LABELS[reduce]}
            </div>
          </div>
        );
      })}
    </div>
  );
}
