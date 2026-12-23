import { useMemo, useState } from "react";
import { CartesianGrid, Legend, Line, LineChart, ReferenceArea, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { LpFormulation } from "@/api/types/optimizer";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { SeriesStylePopover } from "@/shared/components/SeriesStylePopover";
import { PREFERENCE_KEYS } from "@/shared/hooks/usePreference";
import { CHART_COLORS } from "@/shared/lib/chartPalette";
import { DASH_ARRAY, type SeriesStyle } from "@/shared/lib/seriesStyles";
import { useChartStyles } from "../../hooks/useChartStyles";
import {
  CHART_SPAN_LABELS,
  HORIZON_SERIES_KEYS,
  HORIZON_SERIES_LABELS,
  horizonChartRows,
  horizonWindow,
  slotAtTime,
  type ChartSpan,
  type HorizonSeriesKey,
} from "../../lib/formulation";

// The re-plan's per-slot inputs against the run around it: the run's actual load, PV and prices,
// the forecast the re-plan solved over its own horizon (shaded), and the slot picked. Each line's
// colour, style and width can be changed as in the Historian, and the choice follows the user.

// What each line looks like until the user changes it: forecasts dashed, prices on the right axis.
const DEFAULT_STYLES: Record<HorizonSeriesKey, SeriesStyle> = {
  load: { color: CHART_COLORS.red },
  pv: { color: CHART_COLORS.amber },
  forecastLoad: { color: CHART_COLORS.violet, dash: "dashed" },
  forecastPv: { color: CHART_COLORS.orange, dash: "dashed" },
  importPrice: { color: CHART_COLORS.blue, width: 1 },
  exportPrice: { color: CHART_COLORS.emerald, width: 1, dash: "dotted" },
};

const PRICE_KEYS: ReadonlySet<HorizonSeriesKey> = new Set(["importPrice", "exportPrice"]);
const SPANS = Object.keys(CHART_SPAN_LABELS) as ChartSpan[];
const keys: HorizonSeriesKey[] = [...HORIZON_SERIES_KEYS];

function isChartSpan(value: string): value is ChartSpan {
  return value in CHART_SPAN_LABELS;
}

export function HorizonChart({ formulation, slot, onPickSlot, formatTime }: {
  formulation: LpFormulation;
  slot: number;
  onPickSlot: (slot: number) => void;
  formatTime: (time: number) => string;
}) {
  const [span, setSpan] = useState<ChartSpan>("replan");
  const { resolved, userStyles, setUserStyles } = useChartStyles(PREFERENCE_KEYS.formulationChartStyles, keys, DEFAULT_STYLES);
  const rows = useMemo(() => horizonChartRows(formulation, span), [formulation, span]);
  const horizon = horizonWindow(formulation);
  const pickedTime = Date.parse(formulation.series.times[slot] ?? formulation.series.times[0]);

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div className="space-y-1">
          <Label htmlFor="horizon-span" className="text-xs text-muted-foreground">Show</Label>
          <Select value={span} onValueChange={value => { if (isChartSpan(value)) setSpan(value); }}>
            <SelectTrigger id="horizon-span" className="h-8 w-full text-sm sm:w-60"><SelectValue /></SelectTrigger>
            <SelectContent>
              {SPANS.map(option => <SelectItem key={option} value={option}>{CHART_SPAN_LABELS[option]}</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        <SeriesStylePopover
          keys={keys}
          labels={HORIZON_SERIES_LABELS}
          resolved={resolved}
          styles={userStyles}
          onChange={setUserStyles}
        />
      </div>
      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart
            data={rows}
            margin={{ top: 8, right: 8, bottom: 0, left: 0 }}
            onClick={state => {
              const index = state?.activeTooltipIndex;
              if (index === null || index === undefined) return;
              const row = rows[Number(index)];
              const picked = row ? slotAtTime(formulation, row.time) : null;
              if (picked !== null) onPickSlot(picked);
            }}
          >
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="time" type="number" scale="time" domain={["dataMin", "dataMax"]} fontSize={11} minTickGap={40} tickFormatter={formatTime} />
            <YAxis yAxisId="kw" fontSize={11} width={56} unit=" kW" />
            <YAxis yAxisId="price" orientation="right" fontSize={11} width={52} unit=" $" />
            <Tooltip labelFormatter={formatTime} />
            <Legend />
            {span !== "replan" && (
              <ReferenceArea yAxisId="kw" x1={horizon.start} x2={horizon.end} fill={CHART_COLORS.blue} fillOpacity={0.08} label={{ value: "this re-plan", position: "insideTop", fontSize: 10 }} />
            )}
            <ReferenceLine yAxisId="kw" x={pickedTime} stroke="currentColor" strokeOpacity={0.4} />
            {keys.map(key => {
              const style = resolved.get(key);
              if (!style) return null;
              return (
                <Line
                  key={key}
                  yAxisId={PRICE_KEYS.has(key) ? "price" : "kw"}
                  type="stepAfter"
                  dataKey={key}
                  name={HORIZON_SERIES_LABELS[key]}
                  stroke={style.color}
                  strokeWidth={style.width}
                  strokeDasharray={DASH_ARRAY[style.dash]}
                  dot={false}
                  connectNulls={false}
                  isAnimationActive={false}
                />
              );
            })}
          </LineChart>
        </ResponsiveContainer>
      </div>
      <p className="text-xs text-muted-foreground">
        The re-plan solved the dashed forecast (yesterday's same slot), not the actual load and PV. Click inside the re-plan's horizon to pick a slot.
      </p>
    </div>
  );
}
