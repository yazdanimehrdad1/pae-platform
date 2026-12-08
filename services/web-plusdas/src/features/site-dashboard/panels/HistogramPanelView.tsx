import { useMemo } from "react";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { getErrorMessage } from "@/api/client";
import { historianApi } from "@/api/historian";
import type { HistogramPanel } from "@/api/types/siteDashboards";
import { dashboardQueryKey, useDashboardView } from "../context";
import { formatStatValue } from "@/shared/lib/format";
import { describeTarget } from "../lib/targets";
import { seriesColor } from "@/shared/lib/chartPalette";
import { PanelMessage } from "./PanelMessage";

// How often each point's readings fall in each of `bins` equal buckets (shared by all points),
// counted by backend-ot from every stored reading in the time range. Readings outside min..max are
// counted below/above and noted under the chart.
export function HistogramPanelView({ panel }: { panel: HistogramPanel }) {
  const { siteId, range, refetchInterval, devices, formerDevices } = useDashboardView();
  const pointIds = useMemo(() => panel.targets.map(target => target.point_id), [panel.targets]);
  const { data, isLoading, error } = useQuery({
    queryKey: [...dashboardQueryKey(siteId), "histogram", pointIds.join(","), range, panel.bins, panel.min, panel.max],
    queryFn: () => historianApi.getHistogram({ siteId, pointIds, timeRange: range, bins: panel.bins, min: panel.min, max: panel.max }),
    enabled: pointIds.length > 0,
    refetchInterval,
    refetchOnWindowFocus: false,
    placeholderData: keepPreviousData,
  });

  const series = useMemo(() => panel.targets.map((target, index) => {
    const info = describeTarget(target, devices, formerDevices);
    return { key: String(target.point_id), name: info.label, unit: info.unit, color: target.color || seriesColor(index) };
  }), [panel.targets, devices, formerDevices]);

  const rows = useMemo(() => {
    if (!data || data.min == null || data.bin_width == null) return [];
    const { min, bin_width: width } = data;
    return Array.from({ length: data.bins }, (_, bucket) => {
      const row: Record<string, number | string> = {
        bucket: `${formatStatValue(min + bucket * width, panel.decimals)} – ${formatStatValue(min + (bucket + 1) * width, panel.decimals)}`,
      };
      for (const counts of data.points ?? []) row[String(counts.point_id)] = counts.counts[bucket] ?? 0;
      return row;
    });
  }, [data, panel.decimals]);

  if (isLoading) return <PanelMessage>Loading…</PanelMessage>;
  if (error && !data) return <PanelMessage tone="error">{getErrorMessage(error, "Could not load the histogram.")}</PanelMessage>;
  if (rows.length === 0) return <PanelMessage>No readings in this time range.</PanelMessage>;

  const unit = panel.unit ?? series[0]?.unit ?? null;
  const outside = (data?.points ?? []).filter(counts => (counts.below ?? 0) + (counts.above ?? 0) > 0);

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="min-h-0 flex-1">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={rows} margin={{ top: 4, right: 12, bottom: 0, left: 0 }} barCategoryGap={1}>
            <CartesianGrid strokeDasharray="3 3" className="stroke-border" vertical={false} />
            <XAxis dataKey="bucket" tick={{ fontSize: 10 }} minTickGap={16} />
            <YAxis allowDecimals={false} tick={{ fontSize: 11 }} width={48} />
            <Tooltip
              labelFormatter={bucket => (unit ? `${bucket} ${unit}` : String(bucket))}
              formatter={(count: number) => `${count} readings`}
              contentStyle={{ fontSize: 12 }}
            />
            {series.length > 1 && <Legend wrapperStyle={{ fontSize: 12 }} />}
            {series.map(line => <Bar key={line.key} dataKey={line.key} name={line.name} fill={line.color} isAnimationActive={false} />)}
          </BarChart>
        </ResponsiveContainer>
      </div>
      {outside.length > 0 && (
        <p className="truncate text-[11px] text-muted-foreground">
          Outside the buckets: {outside.map(counts => {
            const name = series.find(line => line.key === String(counts.point_id))?.name ?? `Point ${counts.point_id}`;
            return `${name} ${counts.below ?? 0} below, ${counts.above ?? 0} above`;
          }).join(" · ")}
        </p>
      )}
    </div>
  );
}
