import type { LinePoint } from "../sampling/chartRows";
import { latestAtOrBefore } from "../sampling/tooltip";
import type { buildStepLayout } from "./discrete/stepSeries";

type StepLayout = ReturnType<typeof buildStepLayout>;

// The hovered time, each analog line's latest sample at or before it (looked up in the line's own
// samples, since lines don't share timestamps), and the step series' states.
export function TrendTooltip({ active, label, payload, lines, analogKeys, pointLabels, colorByKey, formatTime, stepLayout }: {
  active?: boolean;
  label?: number;
  payload?: Array<{ dataKey?: string | number; name?: string; value?: number; color?: string }>;
  lines: Record<string, LinePoint[]>;
  analogKeys: string[];
  pointLabels: Record<string, string>;
  colorByKey: Map<string, string>;
  formatTime: (timestamp: number) => string;
  stepLayout: StepLayout | null;
}) {
  if (!active || typeof label !== 'number') return null;
  const analog = analogKeys
    .map(key => ({ key, value: latestAtOrBefore(lines[key] ?? [], key, label) }))
    .filter(entry => entry.value !== null);
  const steps = (payload ?? []).filter((item): item is typeof item & { value: number } =>
    !analogKeys.includes(String(item.dataKey)) && item.value != null);
  if (analog.length === 0 && steps.length === 0) return null;
  return (
    <div className="rounded-lg border border-border bg-card p-2 text-sm shadow-sm">
      <div className="mb-1 font-medium">{formatTime(label)}</div>
      {analog.map(({ key, value }) => (
        <div key={key} style={{ color: colorByKey.get(key) }}>{pointLabels[key] ?? key}: {value}</div>
      ))}
      {steps.map(item => (
        <div key={String(item.dataKey)} style={{ color: item.color }}>{item.name}: {stepLayout?.tooltipLabel(item.dataKey, item.value) ?? item.value}</div>
      ))}
    </div>
  );
}
