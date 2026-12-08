import type { BarGaugePanel } from "@/api/types/siteDashboards";
import { cn } from "@/lib/utils";
import { useDashboardView } from "../context";
import { usePanelSeries } from "../hooks/usePanelSeries";
import { formatStatValue } from "@/shared/lib/format";
import { describeTarget, reduceSamples, targetSelectionId, thresholdColor } from "../lib/targets";
import { seriesColor } from "@/shared/lib/chartPalette";
import { PanelMessage } from "./PanelMessage";

// Each target's series reduced to one value, drawn as a bar filled from min to max on one shared
// scale, colored by the thresholds (else the target's color). Horizontal: a row per target;
// vertical: a column per target.
export function BarGaugePanelView({ panel }: { panel: BarGaugePanel }) {
  const { devices, formerDevices } = useDashboardView();
  const { samples, isLoading, isError } = usePanelSeries(panel.targets);
  if (isLoading) return <PanelMessage>Loading…</PanelMessage>;
  if (isError && samples.size === 0) return <PanelMessage tone="error">Could not load the data.</PanelMessage>;

  const min = panel.min;
  const max = panel.max;
  const vertical = panel.orientation === "vertical";
  const bars = panel.targets.map((target, index) => {
    const selectionId = targetSelectionId(target);
    const value = reduceSamples(samples.get(selectionId) ?? [], panel.reduce ?? "last");
    const info = describeTarget(target, devices, formerDevices);
    const span = (max ?? 0) - (min ?? 0);
    const fraction = value === null || span <= 0 ? 0 : Math.min(1, Math.max(0, (value - (min ?? 0)) / span));
    return {
      key: selectionId,
      label: info.label,
      text: `${formatStatValue(value, panel.decimals)}${value !== null && (panel.unit ?? info.unit) ? ` ${panel.unit ?? info.unit}` : ""}`,
      fraction,
      color: thresholdColor(value, panel.thresholds) ?? target.color ?? seriesColor(index),
    };
  });

  if (vertical) {
    return (
      <div className="flex h-full min-h-0 items-stretch gap-2">
        {bars.map(bar => (
          <div key={bar.key} className="flex min-w-0 flex-1 flex-col items-center gap-1">
            <span className="text-xs font-semibold tabular-nums">{bar.text}</span>
            <div className="relative w-full max-w-12 flex-1 overflow-hidden rounded bg-muted">
              <div className="absolute inset-x-0 bottom-0 rounded" style={{ height: `${bar.fraction * 100}%`, backgroundColor: bar.color }} />
            </div>
            <span className="w-full truncate text-center text-[11px] text-muted-foreground" title={bar.label}>{bar.label}</span>
          </div>
        ))}
      </div>
    );
  }

  return (
    <div className={cn("flex h-full min-h-0 flex-col justify-center gap-2 overflow-auto")}>
      {bars.map(bar => (
        <div key={bar.key} className="space-y-0.5">
          <div className="flex items-baseline justify-between gap-2 text-xs">
            <span className="truncate text-muted-foreground" title={bar.label}>{bar.label}</span>
            <span className="shrink-0 font-semibold tabular-nums">{bar.text}</span>
          </div>
          <div className="h-3 overflow-hidden rounded bg-muted">
            <div className="h-full rounded" style={{ width: `${bar.fraction * 100}%`, backgroundColor: bar.color }} />
          </div>
        </div>
      ))}
      <div className="flex justify-between text-[10px] text-muted-foreground">
        <span>{formatStatValue(min)}</span><span>{formatStatValue(max)}</span>
      </div>
    </div>
  );
}
