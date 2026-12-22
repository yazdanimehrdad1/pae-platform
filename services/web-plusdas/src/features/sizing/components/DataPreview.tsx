import { useState } from "react";
import { Loader2, RefreshCw } from "lucide-react";
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { getErrorMessage } from "@/api/client";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { CHART_COLORS } from "@/shared/lib/chartPalette";
import { useProfilePreview } from "../hooks/useSizing";
import { previewRequest, type StudyDraft } from "../lib/draft";
import { formatDay, formatMoment } from "../lib/explain";
import { averageDayRows, dataRange, monthRows, peakDayRows } from "../lib/preview";
import { formatKw } from "../lib/results";

/** "Show my data": the load and PV a run would size against, read with the inputs as they were
 * when it opened (Update reads them again after an edit, so typing doesn't reread the historian). */
export function DataPreview({ draft }: { draft: StudyDraft }) {
  const current = previewRequest(draft);
  const [shown, setShown] = useState(current);
  const preview = useProfilePreview(shown);
  const [dayLabel, setDayLabel] = useState<string | null>(null);
  const changed = JSON.stringify(current) !== JSON.stringify(shown);

  if (!shown) return <p className="text-xs text-muted-foreground">Complete the load profile first.</p>;
  if (preview.isPending) {
    return <p className="flex items-center gap-2 text-xs text-muted-foreground"><Loader2 aria-hidden className="h-3.5 w-3.5 animate-spin" />Reading the data…</p>;
  }
  if (preview.isError) return <p className="text-xs text-destructive">{getErrorMessage(preview.error)}</p>;

  const data = preview.data;
  const hasPv = data.pv_kwh !== null;
  const selected = data.typical_days.find(day => day.label === dayLabel) ?? data.typical_days[0];
  return (
    <div className="space-y-4 rounded-md border p-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <p className="text-xs text-muted-foreground">
          {dataRange(data)} ({data.days.toFixed(0)} days, {data.timezone}).
          {" "}Load: {formatKw(data.load_kwh / 1000, "MWh")}, mean {formatKw(data.load_mean_kw)}, peak {formatKw(data.load_peak_kw)} at {formatMoment(data.load_peak_time, data.timezone)}.
          {data.load_missing_pct > 0 ? ` ${data.load_missing_pct.toFixed(1)}% of the slots had no reading (filled in).` : ""}
          {hasPv ? ` PV: ${formatKw((data.pv_kwh ?? 0) / 1000, "MWh")}, peak ${formatKw(data.pv_peak_kw)}.` : ""}
        </p>
        {changed && (
          <Button type="button" size="sm" variant="outline" onClick={() => setShown(current)} disabled={!current}>
            <RefreshCw aria-hidden className="mr-1 h-3.5 w-3.5" />Update to the edited inputs
          </Button>
        )}
      </div>
      {data.notes.length > 0 && (
        <ul className="list-disc space-y-0.5 pl-5 text-xs text-muted-foreground">{data.notes.map(note => <li key={note}>{note}</li>)}</ul>
      )}

      <div className="grid gap-4 xl:grid-cols-2">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-sm font-medium">Average day</p>
            <Select value={selected?.label} onValueChange={setDayLabel}>
              <SelectTrigger className="h-7 w-auto text-xs"><SelectValue /></SelectTrigger>
              <SelectContent>
                {data.typical_days.map(day => <SelectItem key={day.label} value={day.label}>{day.label} ({day.days} days)</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
          {selected && (
            <div className="h-48">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={averageDayRows(selected)} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                  <XAxis dataKey="hour" fontSize={10} minTickGap={24} />
                  <YAxis fontSize={10} width={56} unit=" kW" />
                  <Tooltip formatter={(value: number) => formatKw(value)} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Line type="monotone" dataKey="load" name="Load" stroke={CHART_COLORS.blue} dot={false} />
                  {hasPv && <Line type="monotone" dataKey="pv" name="PV" stroke={CHART_COLORS.amber} dot={false} />}
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="space-y-1">
          <p className="text-sm font-medium">Peak day, {formatDay(data.peak_day.date)}</p>
          <div className="h-48">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={peakDayRows(data)} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                <XAxis dataKey="time" fontSize={10} minTickGap={24} />
                <YAxis fontSize={10} width={56} unit=" kW" />
                <Tooltip formatter={(value: number) => formatKw(value)} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Line type="stepAfter" dataKey="load" name="Load" stroke={CHART_COLORS.blue} dot={false} />
                {hasPv && <Line type="monotone" dataKey="pv" name="PV" stroke={CHART_COLORS.amber} dot={false} />}
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="space-y-1">
        <p className="text-sm font-medium">Months</p>
        <div className="h-48">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={monthRows(data)} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
              <XAxis dataKey="month" fontSize={10} />
              <YAxis yAxisId="mwh" fontSize={10} width={60} unit=" MWh" />
              <YAxis yAxisId="kw" orientation="right" fontSize={10} width={52} unit=" kW" />
              <Tooltip formatter={(value: number, name: string) => formatKw(value, name.startsWith("Peak") ? "kW" : "MWh")} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Bar yAxisId="mwh" dataKey="load" name="Load energy" fill={CHART_COLORS.blue} />
              {hasPv && <Bar yAxisId="mwh" dataKey="pv" name="PV energy" fill={CHART_COLORS.amber} />}
              <Bar yAxisId="kw" dataKey="peak" name="Peak load" fill={CHART_COLORS.red} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
