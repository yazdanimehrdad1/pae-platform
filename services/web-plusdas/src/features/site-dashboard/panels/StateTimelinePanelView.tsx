import { useMemo } from "react";
import type { StateTimelinePanel } from "@/api/types/siteDashboards";
import { formatSiteTime } from "@/shared/lib/siteTime";
import { decodeEnum } from "@/shared/lib/discretePoints";
import { useDashboardView } from "../context";
import { usePanelSeries } from "../hooks/usePanelSeries";
import { formatTick, RANGE_MS } from "../lib/series";
import { describeTarget, targetSelectionId } from "../lib/targets";
import { seriesColor } from "@/shared/lib/chartPalette";
import { PanelMessage } from "./PanelMessage";

interface Band {
  start: number;
  end: number;
  state: number;
}

interface Lane {
  key: string;
  label: string;
  bands: Band[];
  /** The lane's states, each with its name (the point's enum label, else the value) and color. */
  states: { state: number; name: string; color: string }[];
}

// Status points over the time range, one lane per target: a band for each stretch the point stayed
// in one state (from one reading to the next; backend-ot returns every change of a status point),
// named by the point's enum labels and colored per state. Gaps (outages) are left empty.
export function StateTimelinePanelView({ panel }: { panel: StateTimelinePanel }) {
  const { devices, formerDevices, range, timeZone } = useDashboardView();
  const { samples, isLoading, isError } = usePanelSeries(panel.targets);

  const lanes = useMemo<Lane[]>(() => {
    const now = Date.now();
    return panel.targets.map(target => {
      const key = targetSelectionId(target);
      const info = describeTarget(target, devices, formerDevices);
      const point = devices.flatMap(device => device.points).find(candidate => candidate.id === target.point_id);
      const enumDetail = target.bit == null ? point?.enum_detail : null;
      const series = samples.get(key) ?? [];
      const bands: Band[] = [];
      series.forEach((sample, index) => {
        if (sample.value === null) return;
        const end = series[index + 1]?.time ?? now;
        const state = Math.round(sample.value);
        const last = bands.at(-1);
        if (last && last.state === state && last.end === sample.time) last.end = end;
        else bands.push({ start: sample.time, end, state });
      });
      // Colors follow the point's own state order (its enum labels), so a state keeps its color.
      const known = Object.keys(enumDetail ?? {}).map(Number).filter(Number.isFinite).sort((left, right) => left - right);
      const seen = [...new Set(bands.map(band => band.state))].sort((left, right) => left - right);
      const order = [...known, ...seen.filter(state => !known.includes(state))];
      const states = order.filter(state => seen.includes(state)).map(state => ({
        state,
        name: enumDetail ? decodeEnum(state, enumDetail) : String(state),
        color: seriesColor(order.indexOf(state)),
      }));
      return { key, label: info.label, bands, states };
    });
  }, [panel.targets, devices, formerDevices, samples]);

  if (isLoading) return <PanelMessage>Loading…</PanelMessage>;
  if (isError && samples.size === 0) return <PanelMessage tone="error">Could not load the data.</PanelMessage>;
  if (lanes.every(lane => lane.bands.length === 0)) return <PanelMessage>No data in this time range.</PanelMessage>;

  const end = Date.now();
  const start = end - RANGE_MS[range];
  const position = (time: number) => Math.min(100, Math.max(0, ((time - start) / (end - start)) * 100));
  const withDate = RANGE_MS[range] > RANGE_MS["1D"];
  const ticks = [0, 0.25, 0.5, 0.75, 1].map(fraction => start + fraction * (end - start));

  return (
    <div className="flex h-full min-h-0 flex-col gap-1 text-xs">
      <div className="min-h-0 flex-1 space-y-1 overflow-auto">
        {lanes.map(lane => (
          <div key={lane.key} className="flex items-center gap-2">
            <span className="w-32 shrink-0 truncate text-muted-foreground" title={lane.label}>{lane.label}</span>
            <div className="relative h-6 min-w-0 flex-1 overflow-hidden rounded bg-muted/40">
              {lane.bands.filter(band => band.end > start).map(band => {
                const state = lane.states.find(candidate => candidate.state === band.state);
                const left = position(band.start);
                return (
                  <div
                    key={band.start}
                    className="absolute inset-y-0"
                    style={{ left: `${left}%`, width: `${Math.max(0.2, position(band.end) - left)}%`, backgroundColor: state?.color }}
                    title={`${state?.name ?? band.state}: ${formatSiteTime(band.start, timeZone, { withDate: true })} – ${formatSiteTime(band.end, timeZone, { withDate: true })}`}
                  />
                );
              })}
            </div>
          </div>
        ))}
      </div>
      <div className="flex justify-between pl-[8.5rem] text-[10px] text-muted-foreground">
        {ticks.map(tick => <span key={tick}>{formatTick(tick, timeZone, withDate)}</span>)}
      </div>
      {(panel.show_legend ?? true) && (
        <div className="flex flex-wrap gap-x-3 gap-y-0.5 text-[11px] text-muted-foreground">
          {lanes.flatMap(lane => lane.states.map(state => (
            <span key={`${lane.key}:${state.state}`} className="flex items-center gap-1">
              <span className="h-2 w-2 rounded-sm" style={{ backgroundColor: state.color }} />
              {lanes.length > 1 ? `${lane.label}: ${state.name}` : state.name}
            </span>
          )))}
        </div>
      )}
    </div>
  );
}
