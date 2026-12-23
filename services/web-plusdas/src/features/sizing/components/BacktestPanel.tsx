import { useMemo, useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { Loader2, Play, Sigma } from "lucide-react";
import { CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { getErrorMessage } from "@/api/client";
import type { BacktestRequest, BacktestResponse, SizingStudyInputs } from "@/api/types/optimizer";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { SeriesStylePopover } from "@/shared/components/SeriesStylePopover";
import { PREFERENCE_KEYS } from "@/shared/hooks/usePreference";
import { CHART_COLORS } from "@/shared/lib/chartPalette";
import { DASH_ARRAY, type SeriesStyle } from "@/shared/lib/seriesStyles";
import { cn } from "@/lib/utils";
import { useBacktest } from "../hooks/useBacktest";
import { useChartStyles } from "../hooks/useChartStyles";
import { useProfilePreview } from "../hooks/useSizing";
import {
  BACKTEST_CHART_KEYS,
  BACKTEST_CHART_LABELS,
  BACKTEST_MAX_DAYS,
  BACKTEST_RESOLVE_MINUTES,
  RUN_HELP,
  backtestChartRows,
  backtestRequest,
  captureSummary,
  replayedDays,
  backtestDateRange,
  defaultBacktestDraft,
  type BacktestChartKey,
  type BacktestDataSpan,
  type BacktestDraft,
  type BacktestSize,
} from "../lib/backtest";
import type { FormulationState } from "../lib/formulation";
import { formatAmount, formatKw } from "../lib/results";

/** The EMS backtest: replays a size on the inputs' own data with the scheduler re-planning as it
 * would on site, against no battery and perfect hindsight. The data preview gives the dates the
 * data covers; a sizing result adds its sizes to pick from. */
export function BacktestPanel({ inputs, sizes = [], featuredIndex = null, title, description, fixAction }: {
  inputs: SizingStudyInputs;
  sizes?: BacktestSize[];
  featuredIndex?: number | null;
  title: string;
  description: string;
  /** Where the inputs can be fixed (a study's own page), shown when their data can't be read. */
  fixAction?: ReactNode;
}) {
  const previewBody = useMemo(
    () => (inputs.load ? { timezone: inputs.timezone ?? null, load: inputs.load, pv: inputs.pv ?? null } : null),
    [inputs],
  );
  const preview = useProfilePreview(previewBody);
  const span = preview.data;

  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-base">{title}</CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {!inputs.load && <p className="text-sm text-muted-foreground">Give a load profile first.</p>}
        {preview.isLoading && <p className="text-sm text-muted-foreground">Reading the data...</p>}
        {preview.isError && (
          <div className="flex flex-wrap items-center gap-3">
            <p className="text-sm text-destructive">{getErrorMessage(preview.error)}</p>
            {fixAction}
          </div>
        )}
        {span && (
          // Keyed on the data: new data resets the dates to its own.
          <BacktestForm key={`${span.start}-${span.end}-${span.timezone}`} inputs={inputs} sizes={sizes} featuredIndex={featuredIndex} span={span} />
        )}
      </CardContent>
    </Card>
  );
}

function BacktestForm({ inputs, sizes, featuredIndex, span }: {
  inputs: SizingStudyInputs;
  sizes: BacktestSize[];
  featuredIndex: number | null;
  span: BacktestDataSpan;
}) {
  const [draft, setDraft] = useState<BacktestDraft>(() => defaultBacktestDraft(sizes, featuredIndex, span));
  const backtest = useBacktest();
  const dateRange = backtestDateRange(span);
  const { request, errors } = backtestRequest(inputs, span.timezone, draft, dateRange);
  const onChange = (patch: Partial<BacktestDraft>) => setDraft(current => ({ ...current, ...patch }));

  const onSize = (value: string) => {
    if (value === "custom") return onChange({ candidateIndex: "custom" });
    const index = Number(value);
    const size = sizes[index];
    onChange({ candidateIndex: index, powerKw: String(size.power_kw), energyKwh: String(size.energy_kwh) });
  };

  return (
    <>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {sizes.length > 0 && (
          <div className="space-y-1">
            <Label htmlFor="backtest-size" className="text-xs text-muted-foreground">Size</Label>
            <Select value={String(draft.candidateIndex)} onValueChange={onSize}>
              <SelectTrigger id="backtest-size" className="h-8 text-sm"><SelectValue /></SelectTrigger>
              <SelectContent>
                {sizes.map((size, index) => (
                  <SelectItem key={`${size.power_kw}-${size.energy_kwh}`} value={String(index)}>
                    {formatKw(size.power_kw)} / {formatKw(size.energy_kwh, "kWh")}
                    {index === featuredIndex ? " (featured)" : ""}
                  </SelectItem>
                ))}
                <SelectItem value="custom">Another size</SelectItem>
              </SelectContent>
            </Select>
          </div>
        )}
        {draft.candidateIndex === "custom" && (
          <>
            <Field id="backtest-power" label="Battery power (kW)" value={draft.powerKw} onChange={powerKw => onChange({ powerKw })} />
            <Field id="backtest-energy" label="Battery energy (kWh)" value={draft.energyKwh} onChange={energyKwh => onChange({ energyKwh })} />
          </>
        )}
        <div className="space-y-1">
          <Label htmlFor="backtest-start" className="text-xs text-muted-foreground">First day ({span.timezone})</Label>
          <Input id="backtest-start" type="date" className="h-8 text-sm" min={dateRange.first} max={dateRange.last} value={draft.startDate} onChange={event => onChange({ startDate: event.target.value })} />
        </div>
        <Field id="backtest-days" label={`Days (1 to ${BACKTEST_MAX_DAYS})`} value={draft.days} onChange={days => onChange({ days })} />
        <div className="space-y-1">
          <Label htmlFor="backtest-resolve" className="text-xs text-muted-foreground">Re-plan every</Label>
          <Select value={String(draft.resolveMinutes)} onValueChange={value => onChange({ resolveMinutes: Number(value) })}>
            <SelectTrigger id="backtest-resolve" className="h-8 text-sm"><SelectValue /></SelectTrigger>
            <SelectContent>
              {BACKTEST_RESOLVE_MINUTES.map(minutes => (
                <SelectItem key={minutes} value={String(minutes)}>{minutes < 60 ? `${minutes} min` : `${minutes / 60} h`}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>
      {errors.length > 0 && <ul className="list-disc space-y-1 pl-5 text-xs text-destructive">{errors.map(error => <li key={error}>{error}</li>)}</ul>}
      <div className="flex flex-wrap items-center gap-3">
        <Button size="sm" className="gap-1.5" disabled={request === null || backtest.isPending} onClick={() => request && backtest.mutate(request)}>
          {backtest.isPending ? <Loader2 aria-hidden className="h-4 w-4 animate-spin" /> : <Play aria-hidden className="h-4 w-4" />}
          {backtest.isPending ? "Replaying..." : "Run optimization"}
        </Button>
        <span className="text-xs text-muted-foreground">
          The data covers {dateRange.first} to {dateRange.last} (after a day of forecast warm-up). A week takes a few seconds, a month about ten.
        </span>
      </div>
      {backtest.isError && <p className="text-sm text-destructive">{getErrorMessage(backtest.error)}</p>}
      {backtest.data && backtest.variables && <BacktestResult response={backtest.data} request={backtest.variables} />}
    </>
  );
}

function Field({ id, label, value, onChange }: { id: string; label: string; value: string; onChange: (value: string) => void }) {
  return (
    <div className="space-y-1">
      <Label htmlFor={id} className="text-xs text-muted-foreground">{label}</Label>
      <Input id={id} inputMode="decimal" className="h-8 text-sm" value={value} onChange={event => onChange(event.target.value)} />
    </div>
  );
}

// What the run's lines look like until the user changes them (the Styles popover).
const BACKTEST_CHART_DEFAULTS: Record<BacktestChartKey, SeriesStyle> = {
  withoutBattery: { color: CHART_COLORS.red, width: 1 },
  optimizer: { color: CHART_COLORS.emerald, width: 1 },
  pv: { color: CHART_COLORS.amber, width: 1 },
  soc: { color: CHART_COLORS.blue, width: 1, dash: "dashed" },
};

function BacktestResult({ response, request }: { response: BacktestResponse; request: BacktestRequest }) {
  const styles = useChartStyles(PREFERENCE_KEYS.runChartStyles, BACKTEST_CHART_KEYS, BACKTEST_CHART_DEFAULTS);
  const formulationState: FormulationState = { request };
  const rows = backtestChartRows(response);
  const timeZone = response.timezone;
  const tick = new Intl.DateTimeFormat(undefined, { timeZone, month: "short", day: "numeric" });
  const full = new Intl.DateTimeFormat(undefined, { timeZone, month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
  const hasPv = response.pv_kw.some(value => value > 0);

  return (
    <div className="space-y-4 border-t pt-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <p className="text-sm">{captureSummary(response)}</p>
        <Button asChild size="sm" variant="outline" className="gap-1.5">
          <Link to="/optimizer/run/formulation" state={formulationState}>
            <Sigma aria-hidden className="h-4 w-4" />Show the formulation
          </Link>
        </Button>
      </div>
      <div className="overflow-x-auto">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Policy</TableHead>
              <TableHead className="text-right">Bill</TableHead>
              <TableHead className="text-right">Savings</TableHead>
              <TableHead className="text-right">Peak import</TableHead>
              <TableHead className="text-right">Discharged</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {response.runs.map(run => (
              <TableRow key={run.name} className={cn(run.name === "lp_persistence" && "bg-emerald-500/10 font-medium")}>
                <TableCell>
                  <span className="block">{run.label}</span>
                  <span className="block text-xs font-normal text-muted-foreground">{RUN_HELP[run.name]}</span>
                </TableCell>
                <TableCell className="text-right">{formatAmount(run.bill_total)}</TableCell>
                <TableCell className="text-right">{run.name === "no_battery" ? "—" : formatAmount(run.bill_savings)}</TableCell>
                <TableCell className="text-right">{formatKw(run.peak_import_kw)}</TableCell>
                <TableCell className="text-right">{formatKw(run.discharged_kwh, "kWh")}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
      <p className="text-xs text-muted-foreground">
        Of what the optimizer misses against hindsight, forecast error costs {formatAmount(response.forecast_loss)} and
        re-planning over a rolling horizon {formatAmount(response.control_loss)} (on the plan's own pricing). Billed on{" "}
        {response.tariff_name} (version {response.tariff.version}); {replayedDays(response)} days from {tick.format(Date.parse(response.start))}, {timeZone}.
      </p>
      <div className="flex justify-end">
        <SeriesStylePopover
          keys={[...BACKTEST_CHART_KEYS]}
          labels={BACKTEST_CHART_LABELS}
          resolved={styles.resolved}
          styles={styles.userStyles}
          onChange={styles.setUserStyles}
        />
      </div>
      <div className="h-72">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={rows} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="time" type="number" scale="time" domain={["dataMin", "dataMax"]} fontSize={11} minTickGap={40} tickFormatter={(time: number) => tick.format(time)} />
            <YAxis yAxisId="kw" fontSize={11} width={56} unit=" kW" />
            <YAxis yAxisId="soc" orientation="right" fontSize={11} width={44} domain={[0, 100]} unit="%" />
            <Tooltip labelFormatter={(time: number) => full.format(time)} />
            <Legend />
            <ReferenceLine yAxisId="kw" y={0} stroke="currentColor" strokeOpacity={0.3} />
            {BACKTEST_CHART_KEYS.map(key => {
              const style = styles.resolved.get(key);
              if (!style || (key === "pv" && !hasPv)) return null;
              return (
                <Line
                  key={key}
                  yAxisId={key === "soc" ? "soc" : "kw"}
                  type={key === "pv" || key === "soc" ? "monotone" : "stepAfter"}
                  dataKey={key}
                  name={BACKTEST_CHART_LABELS[key]}
                  stroke={style.color}
                  strokeWidth={style.width}
                  strokeDasharray={DASH_ARRAY[style.dash]}
                  dot={false}
                  isAnimationActive={false}
                />
              );
            })}
          </LineChart>
        </ResponsiveContainer>
      </div>
      {response.notes.length > 0 && (
        <ul className="list-disc space-y-1 pl-5 text-xs text-muted-foreground">{response.notes.map(note => <li key={note}>{note}</li>)}</ul>
      )}
    </div>
  );
}
