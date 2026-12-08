import { useMemo } from "react";
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { TimeseriesPanel } from "@/api/types/siteDashboards";
import { formatSiteTime } from "@/shared/lib/siteTime";
import { useDashboardView } from "../context";
import { usePanelSeries } from "../hooks/usePanelSeries";
import { formatTick, RANGE_MS } from "../lib/series";
import { formatStatValue } from "@/shared/lib/format";
import { describeTarget, targetSelectionId } from "../lib/targets";
import { seriesColor } from "@/shared/lib/chartPalette";
import { PanelMessage } from "./PanelMessage";

// Every target as its own line, each at its own sample times (no resampling), on one shared value
// axis; forecasts dashed. The time axis is the dashboard's time range, ending now.
export function TimeseriesPanelView({ panel }: { panel: TimeseriesPanel }) {
  const { devices, formerDevices, range, timeZone } = useDashboardView();
  const { samples, isLoading, isError } = usePanelSeries(panel.targets);

  const lines = useMemo(() => panel.targets.map((target, index) => {
    const selectionId = targetSelectionId(target);
    const info = describeTarget(target, devices, formerDevices);
    return {
      key: selectionId,
      name: info.unit ? `${info.label} (${info.unit})` : info.label,
      color: target.color || seriesColor(index),
      dashed: target.kind === "pv_forecast" || target.kind === "load_forecast",
      data: (samples.get(selectionId) ?? []).map(sample => ({ time: sample.time, [selectionId]: sample.value })),
    };
  }), [panel.targets, devices, formerDevices, samples]);

  const hasData = lines.some(line => line.data.some(row => row[line.key] !== null));
  if (isLoading) return <PanelMessage>Loading…</PanelMessage>;
  if (isError && !hasData) return <PanelMessage tone="error">Could not load the data.</PanelMessage>;
  if (!hasData) return <PanelMessage>No data in this time range.</PanelMessage>;

  const now = Date.now();
  const domain: [number, number] = [now - RANGE_MS[range], now];
  const withDate = RANGE_MS[range] > RANGE_MS["1D"];
  const yDomain: [number | string, number | string] = [panel.y_min ?? "auto", panel.y_max ?? "auto"];

  return (
    <ResponsiveContainer width="100%" height="100%">
      <LineChart margin={{ top: 4, right: 12, bottom: 0, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
        <XAxis
          dataKey="time" type="number" scale="time" domain={domain} allowDataOverflow
          tickFormatter={time => formatTick(time, timeZone, withDate)}
          tick={{ fontSize: 11 }} minTickGap={40}
        />
        <YAxis
          domain={yDomain} allowDataOverflow={panel.y_min != null || panel.y_max != null}
          tickFormatter={value => formatStatValue(value)} tick={{ fontSize: 11 }} width={56}
        />
        <Tooltip
          labelFormatter={time => formatSiteTime(Number(time), timeZone, { withDate: true })}
          formatter={value => formatStatValue(typeof value === "number" ? value : null)}
          contentStyle={{ fontSize: 12 }}
        />
        {(panel.show_legend ?? true) && <Legend wrapperStyle={{ fontSize: 12 }} />}
        {lines.map(line => (
          <Line
            key={line.key} data={line.data} dataKey={line.key} name={line.name}
            type={panel.style === "step" || line.dashed ? "stepAfter" : "linear"}
            stroke={line.color} strokeWidth={1.5} strokeDasharray={line.dashed ? "5 4" : undefined}
            dot={false} isAnimationActive={false}
          />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}
