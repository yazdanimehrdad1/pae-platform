import type { GaugePanel } from "@/api/types/siteDashboards";
import { useDashboardView } from "../context";
import { usePanelSeries } from "../hooks/usePanelSeries";
import { formatStatValue } from "@/shared/lib/format";
import { describeTarget, reduceSamples, targetSelectionId, thresholdColor } from "../lib/targets";
import { seriesColor } from "@/shared/lib/chartPalette";
import { PanelMessage } from "./PanelMessage";

// A half-circle dial from min to max: the thresholds as colored bands on the rim, the value as
// the filled arc, and the number under it.
const RADIUS = 80;
const STROKE = 14;
const CENTER = { x: 100, y: 95 };

function point(fraction: number, radius: number) {
  const angle = Math.PI * (1 - fraction);
  return { x: CENTER.x + radius * Math.cos(angle), y: CENTER.y - radius * Math.sin(angle) };
}

function arc(from: number, to: number, radius: number): string {
  const start = point(from, radius);
  const end = point(to, radius);
  return `M ${start.x} ${start.y} A ${radius} ${radius} 0 0 1 ${end.x} ${end.y}`;
}

const clamp = (fraction: number) => Math.min(1, Math.max(0, fraction));

export function GaugePanelView({ panel }: { panel: GaugePanel }) {
  const { devices, formerDevices } = useDashboardView();
  const { samples, isLoading, isError } = usePanelSeries(panel.targets);
  const [target] = panel.targets;
  if (!target) return <PanelMessage>Pick a series.</PanelMessage>;
  if (isLoading) return <PanelMessage>Loading…</PanelMessage>;
  if (isError && samples.size === 0) return <PanelMessage tone="error">Could not load the data.</PanelMessage>;

  const min = panel.min ?? 0;
  const max = panel.max ?? 100;
  const value = reduceSamples(samples.get(targetSelectionId(target)) ?? [], panel.reduce ?? "last");
  const info = describeTarget(target, devices, formerDevices);
  const fractionOf = (number: number) => clamp((number - min) / (max - min));
  const color = thresholdColor(value, panel.thresholds) ?? target.color ?? seriesColor(0);
  const thresholds = panel.thresholds ?? [];
  const bands = thresholds.map((threshold, index) => ({
    from: fractionOf(threshold.value),
    to: index + 1 < thresholds.length ? fractionOf(thresholds[index + 1].value) : 1,
    color: threshold.color,
  })).filter(band => band.to > band.from);
  const unit = panel.unit ?? info.unit;

  return (
    <div className="flex h-full min-h-0 flex-col items-center justify-center">
      <svg viewBox="0 0 200 110" className="max-h-full w-full max-w-[22rem] flex-1" role="img" aria-label={`${info.label}: ${formatStatValue(value, panel.decimals)}`}>
        <path d={arc(0, 1, RADIUS)} fill="none" className="stroke-muted" strokeWidth={STROKE} />
        {bands.map(band => (
          <path key={`${band.from}-${band.color}`} d={arc(band.from, band.to, RADIUS + STROKE / 2 + 3)} fill="none" stroke={band.color} strokeWidth={3} />
        ))}
        {value !== null && fractionOf(value) > 0 && (
          <path d={arc(0, fractionOf(value), RADIUS)} fill="none" stroke={color} strokeWidth={STROKE} />
        )}
        <text x={CENTER.x} y={CENTER.y - 8} textAnchor="middle" className="fill-foreground text-[26px] font-semibold tabular-nums">
          {formatStatValue(value, panel.decimals)}
        </text>
        {unit && <text x={CENTER.x} y={CENTER.y + 10} textAnchor="middle" className="fill-muted-foreground text-[12px]">{unit}</text>}
        <text x={CENTER.x - RADIUS} y={CENTER.y + 14} textAnchor="middle" className="fill-muted-foreground text-[10px]">{formatStatValue(min)}</text>
        <text x={CENTER.x + RADIUS} y={CENTER.y + 14} textAnchor="middle" className="fill-muted-foreground text-[10px]">{formatStatValue(max)}</text>
      </svg>
      <div className="max-w-full truncate text-xs text-muted-foreground" title={info.label}>{info.label}</div>
    </div>
  );
}
