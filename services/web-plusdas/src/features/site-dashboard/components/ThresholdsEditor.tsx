import { Plus, X } from "lucide-react";
import type { Threshold } from "@/api/types/siteDashboards";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const NEXT_COLORS = ["#10B981", "#F59E0B", "#EF4444", "#3B82F6", "#8B5CF6"];

// From each value up, the number (or the gauge's arc, or the bar) takes that color. `maxThresholds`
// is the panel type's limit (backend-ot's panel-types catalog); none while it loads.
export function ThresholdsEditor({ thresholds, maxThresholds, onChange }: {
  thresholds: Threshold[]; maxThresholds: number | undefined; onChange: (next: Threshold[]) => void;
}) {
  const update = (index: number, change: Partial<Threshold>) =>
    onChange(thresholds.map((threshold, position) => (position === index ? { ...threshold, ...change } : threshold)));

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <Label>Thresholds</Label>
        <Button
          type="button" variant="ghost" size="sm" className="h-7 gap-1" disabled={maxThresholds === undefined || thresholds.length >= maxThresholds}
          onClick={() => onChange([...thresholds, {
            value: (thresholds.at(-1)?.value ?? 0) + 10, color: NEXT_COLORS[thresholds.length % NEXT_COLORS.length],
          }])}
        >
          <Plus className="h-3.5 w-3.5" /> Add
        </Button>
      </div>
      {thresholds.length === 0 && <p className="text-xs text-muted-foreground">None: the number keeps its series color.</p>}
      {thresholds.map((threshold, index) => (
        <div key={index} className="flex items-center gap-2">
          <span className="w-10 shrink-0 text-xs text-muted-foreground">From</span>
          <Input
            type="number" className="h-8" aria-label={`Threshold ${index + 1} value`} value={Number.isFinite(threshold.value) ? threshold.value : ""}
            onChange={event => update(index, { value: event.target.value === "" ? Number.NaN : Number(event.target.value) })}
          />
          <input
            type="color" className="h-8 w-10 shrink-0 cursor-pointer rounded border bg-transparent" aria-label={`Threshold ${index + 1} color`}
            value={threshold.color} onChange={event => update(index, { color: event.target.value })}
          />
          <Button type="button" variant="ghost" size="icon" className="h-8 w-8 shrink-0" aria-label={`Remove threshold ${index + 1}`}
            onClick={() => onChange(thresholds.filter((_, position) => position !== index))}>
            <X className="h-4 w-4" />
          </Button>
        </div>
      ))}
    </div>
  );
}
