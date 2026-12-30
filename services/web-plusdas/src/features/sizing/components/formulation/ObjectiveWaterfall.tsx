import type { FormulationTerm } from "@/api/types/optimizer";
import { CHART_COLORS } from "@/shared/lib/chartPalette";
import { objectiveWaterfall } from "../../lib/formulation";
import { formatAmount } from "../../lib/results";

// The objective as a waterfall: from $0, each term moves the running total (a cost to the right,
// red; a credit to the left, green) and the last bar is the total the solver minimised.

const toPercent = (value: number, low: number, span: number) => `${((value - low) / span) * 100}%`;

export function ObjectiveWaterfall({ terms, total }: { terms: FormulationTerm[]; total: number }) {
  const steps = objectiveWaterfall(terms);
  if (steps.length === 0) return null;
  const extents = [0, total, ...steps.flatMap(step => [step.from, step.to])];
  const low = Math.min(...extents);
  const span = Math.max(...extents) - low || 1;
  const zero = toPercent(0, low, span);

  const bar = (key: string, name: string, from: number, to: number, color: string, value: number, bold = false) => (
    <div key={key} className="grid grid-cols-[9rem_1fr_5.5rem] items-center gap-2 text-xs sm:grid-cols-[12rem_1fr_6rem]">
      <span className={bold ? "font-medium" : "text-muted-foreground"}>{name}</span>
      <div className="relative h-4">
        <div className="absolute inset-y-0 w-px bg-foreground/30" style={{ left: zero }} />
        <div
          className="absolute inset-y-0.5 min-w-[2px] rounded-sm"
          style={{ left: toPercent(Math.min(from, to), low, span), width: `${(Math.abs(to - from) / span) * 100}%`, backgroundColor: color }}
          title={`${name}: ${formatAmount(value)}`}
        />
      </div>
      <span className={`text-right font-mono ${bold ? "font-medium" : ""}`}>{formatAmount(value)}</span>
    </div>
  );

  return (
    <div className="space-y-1.5 rounded-md border p-3">
      {steps.map(step => bar(step.name, step.name, step.from, step.to, step.value >= 0 ? CHART_COLORS.red : CHART_COLORS.emerald, step.value))}
      <div className="border-t pt-1.5">{bar("total", "Total (minimised)", 0, total, CHART_COLORS.blue, total, true)}</div>
      <p className="text-[11px] text-muted-foreground">
        <span style={{ color: CHART_COLORS.red }}>■</span> adds cost · <span style={{ color: CHART_COLORS.emerald }}>■</span> a credit, lowers it · the line is $0
      </p>
    </div>
  );
}
