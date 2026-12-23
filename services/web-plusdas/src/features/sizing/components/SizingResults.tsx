import { Fragment } from "react";
import { CheckCircle2, XCircle } from "lucide-react";
import { CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { SizingResult, SizingSiteOutcome } from "@/api/types/optimizer";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { SeriesStylePopover } from "@/shared/components/SeriesStylePopover";
import { PREFERENCE_KEYS } from "@/shared/hooks/usePreference";
import { CHART_COLORS } from "@/shared/lib/chartPalette";
import { DASH_ARRAY, type SeriesStyle } from "@/shared/lib/seriesStyles";
import { cn } from "@/lib/utils";
import { useChartStyles } from "../hooks/useChartStyles";
import {
  PEAK_DAY_CHART_KEYS,
  PEAK_DAY_CHART_LABELS,
  featuredTitle,
  formatAmount,
  formatHours,
  formatKw,
  formatPct,
  formatYears,
  peakDayRows,
  resultColumns,
  type PeakDayChartKey,
} from "../lib/results";
import { procedureSteps, sizeWhy } from "../lib/explain";

// What the day chart's lines look like until the user changes them (the Styles popover).
const PEAK_DAY_CHART_DEFAULTS: Record<PeakDayChartKey, SeriesStyle> = {
  original: { color: CHART_COLORS.red, width: 1 },
  shaved: { color: CHART_COLORS.emerald, width: 1 },
  pv: { color: CHART_COLORS.amber, width: 1 },
  soc: { color: CHART_COLORS.blue, width: 1, dash: "dashed" },
};

/** The stored result of a run: the featured size against the site without a battery, every size
 * tried, the months and the hardest day. Columns appear only for what the study gave (limits,
 * PV, tariff, costs). */
export function SizingResults({ result }: { result: SizingResult }) {
  const featured = result.candidates[result.featured_index];
  const dayStyles = useChartStyles(PREFERENCE_KEYS.sizingDayChartStyles, PEAK_DAY_CHART_KEYS, PEAK_DAY_CHART_DEFAULTS);
  const columns = resultColumns(result);
  const quality = result.data_quality;
  const limits = result.limits;
  const importLimit = limits?.import_limit_kw ?? null;
  const exportLimit = limits?.export_limit_kw ?? null;
  const day = result.featured_day ? peakDayRows(result.featured_day, result.timezone) : [];
  const size = `${formatKw(featured.power_kw)} / ${formatKw(featured.energy_kwh, "kWh")}`;
  const featuredWhy = sizeWhy(result, result.featured_index);
  // The comparison table's columns, for the reason row under each size that spans them all.
  const columnCount = 4 + [columns.limits, columns.importLimit, columns.pv, columns.pv, columns.capex, columns.bill, columns.npv, columns.npv].filter(Boolean).length;

  const rows: { label: string; without: string; with: string; show: boolean }[] = [
    { label: "Peak grid import", without: formatKw(result.baseline.peak_import_kw), with: formatKw(featured.outcome.peak_import_kw), show: true },
    { label: "Hours over the import limit / yr", without: formatHours(result.baseline.import_over_limit_hours), with: formatHours(featured.outcome.import_over_limit_hours), show: columns.importLimit },
    { label: "Energy over the import limit / yr", without: formatKw(result.baseline.import_over_limit_kwh, "kWh"), with: formatKw(featured.outcome.import_over_limit_kwh, "kWh"), show: columns.importLimit },
    { label: "PV wasted at the export limit / yr", without: wasted(result.baseline), with: wasted(featured.outcome), show: columns.pv && exportLimit !== null },
    { label: "PV used on site", without: formatPct(result.baseline.self_consumption_pct), with: formatPct(featured.outcome.self_consumption_pct), show: columns.pv },
    { label: "Grid import / yr", without: formatKw(result.baseline.grid_import_kwh, "kWh"), with: formatKw(featured.outcome.grid_import_kwh, "kWh"), show: true },
    { label: "Bill / yr (energy + demand)", without: formatAmount(result.annual_bill_before), with: formatAmount(featured.annual_bill_after), show: columns.bill },
  ];

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">{featuredTitle(result)}: {size}</CardTitle>
          <CardDescription>
            {limitsText(importLimit, exportLimit, limits?.allowed_pv_curtailment_pct ?? 0)} {result.candidates.length} sizes tried
            {result.candidates_suggested ? " (suggested)" : ""}.{result.tariff ? ` Billed on ${result.tariff.name} (version ${result.tariff.version}).` : ""}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {featured.outcome.meets_limits !== null && <MeetsLine meets={featured.outcome.meets_limits} />}
          {featuredWhy.lines.length > 0 && (
            <ul className="space-y-0.5 text-sm text-muted-foreground">
              {featuredWhy.lines.map(line => <li key={line}>{line}</li>)}
            </ul>
          )}
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead />
                  <TableHead className="text-right">Without battery</TableHead>
                  <TableHead className="text-right">With {size}</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {rows.filter(row => row.show).map(row => (
                  <TableRow key={row.label}>
                    <TableCell className="text-xs text-muted-foreground">{row.label}</TableCell>
                    <TableCell className="text-right">{row.without}</TableCell>
                    <TableCell className="text-right font-medium">{row.with}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
          {(columns.capex || columns.npv) && (
            <div className="grid gap-3 text-sm sm:grid-cols-4">
              <Stat label="Capex" value={formatAmount(featured.capex)} />
              <Stat label="Net savings, year 1" value={formatAmount(featured.first_year_net_savings)} />
              <Stat label="NPV" value={formatAmount(featured.npv)} />
              <Stat label="Simple payback" value={featured.npv === null ? "—" : formatYears(featured.simple_payback_years)} />
            </div>
          )}
        </CardContent>
      </Card>

      <Procedure result={result} />

      {(result.notes.length > 0 || quality.warnings.length > 0) && (
        <ul className="list-disc space-y-1 pl-5 text-xs text-muted-foreground">
          {[...quality.warnings, ...result.notes].map(note => <li key={note}>{note}</li>)}
        </ul>
      )}

      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Sizes compared</CardTitle>
          <CardDescription>
            Data: {quality.days.toFixed(0)} days, load peak {formatKw(quality.peak_kw)}. Values per year; months in {result.timezone}.
            {result.recommended_index !== null ? " Green: recommended." : ""}
            {columns.limits ? " Under each size: what it lacks, or how much it has to spare." : ""}
          </CardDescription>
        </CardHeader>
        {/* A size container: each reason wraps at the card's visible width (cqw) and stays in view
            while the wider table scrolls sideways. */}
        <CardContent className="overflow-x-auto [container-type:inline-size]">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Power</TableHead>
                <TableHead>Energy</TableHead>
                {columns.limits && <TableHead>Result</TableHead>}
                <TableHead className="text-right">Peak import</TableHead>
                {columns.importLimit && <TableHead className="text-right">Over limit</TableHead>}
                {columns.pv && <TableHead className="text-right">PV wasted</TableHead>}
                {columns.pv && <TableHead className="text-right">PV used</TableHead>}
                <TableHead className="text-right">Cycles</TableHead>
                {columns.capex && <TableHead className="text-right">Capex</TableHead>}
                {columns.bill && <TableHead className="text-right">Bill</TableHead>}
                {columns.npv && <TableHead className="text-right">NPV</TableHead>}
                {columns.npv && <TableHead className="text-right">Payback</TableHead>}
              </TableRow>
            </TableHeader>
            <TableBody>
              {result.candidates.map((candidate, index) => (
                <Fragment key={`${candidate.power_kw}-${candidate.energy_kwh}`}>
                <TableRow
                  className={cn(
                    columns.limits && "border-b-0",
                    index === result.recommended_index && "bg-emerald-500/10 font-medium",
                    index === result.featured_index && index !== result.recommended_index && "font-medium",
                  )}
                >
                  <TableCell>{formatKw(candidate.power_kw)}</TableCell>
                  <TableCell>{formatKw(candidate.energy_kwh, "kWh")}</TableCell>
                  {columns.limits && (
                    <TableCell>
                      {candidate.outcome.meets_limits
                        ? <span className="flex items-center gap-1 text-emerald-700 dark:text-emerald-400"><CheckCircle2 aria-hidden className="h-4 w-4" />Meets</span>
                        : <span className="flex items-center gap-1 text-red-600"><XCircle aria-hidden className="h-4 w-4" />Fails</span>}
                    </TableCell>
                  )}
                  <TableCell className="text-right">{formatKw(candidate.outcome.peak_import_kw)}</TableCell>
                  {columns.importLimit && <TableCell className="text-right">{formatHours(candidate.outcome.import_over_limit_hours)}</TableCell>}
                  {columns.pv && <TableCell className="text-right">{formatPct(candidate.outcome.pv_curtailed_pct)}</TableCell>}
                  {columns.pv && <TableCell className="text-right">{formatPct(candidate.outcome.self_consumption_pct)}</TableCell>}
                  <TableCell className="text-right">{candidate.cycles_per_year.toFixed(0)}</TableCell>
                  {columns.capex && <TableCell className="text-right">{formatAmount(candidate.capex)}</TableCell>}
                  {columns.bill && <TableCell className="text-right">{formatAmount(candidate.annual_bill_after)}</TableCell>}
                  {columns.npv && <TableCell className="text-right">{formatAmount(candidate.npv)}</TableCell>}
                  {columns.npv && <TableCell className="text-right">{candidate.npv === null ? "—" : formatYears(candidate.simple_payback_years)}</TableCell>}
                </TableRow>
                {columns.limits && (
                  <TableRow className={cn(index === result.recommended_index && "bg-emerald-500/10")}>
                    <TableCell colSpan={columnCount} className="whitespace-normal pb-3 pt-0 text-xs text-muted-foreground">
                      <div className="sticky left-0 max-w-[calc(100cqw-1rem)]">
                        {sizeWhy(result, index).lines.map(line => <p key={line}>{line}</p>)}
                      </div>
                    </TableCell>
                  </TableRow>
                )}
                </Fragment>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {result.featured_day && (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">{result.featured_day.date}</CardTitle>
            <CardDescription>
              {result.featured_day.reason} Grid exchange (+ import, − export) without and with {size}
              {result.featured_day.pv_kw ? ", PV" : ""} and the state of charge.
            </CardDescription>
            <div className="flex justify-end">
              <SeriesStylePopover
                keys={[...PEAK_DAY_CHART_KEYS]}
                labels={PEAK_DAY_CHART_LABELS}
                resolved={dayStyles.resolved}
                styles={dayStyles.userStyles}
                onChange={dayStyles.setUserStyles}
              />
            </div>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={day} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
                <XAxis dataKey="time" fontSize={11} minTickGap={24} />
                <YAxis yAxisId="kw" fontSize={11} width={56} unit=" kW" />
                <YAxis yAxisId="soc" orientation="right" fontSize={11} width={44} domain={[0, 100]} unit="%" />
                <Tooltip />
                <Legend />
                {importLimit !== null && (
                  <ReferenceLine yAxisId="kw" y={importLimit} stroke={CHART_COLORS.red} strokeDasharray="6 4" label={{ value: "Import limit", fontSize: 10, position: "insideTopLeft" }} />
                )}
                {exportLimit !== null && (
                  <ReferenceLine yAxisId="kw" y={-exportLimit} stroke={CHART_COLORS.orange} strokeDasharray="6 4" label={{ value: "Export limit", fontSize: 10, position: "insideBottomLeft" }} />
                )}
                {PEAK_DAY_CHART_KEYS.map(key => {
                  const style = dayStyles.resolved.get(key);
                  if (!style || (key === "pv" && !result.featured_day?.pv_kw)) return null;
                  return (
                    <Line
                      key={key}
                      yAxisId={key === "soc" ? "soc" : "kw"}
                      type={key === "pv" || key === "soc" ? "monotone" : "stepAfter"}
                      dataKey={key}
                      name={PEAK_DAY_CHART_LABELS[key]}
                      stroke={style.color}
                      strokeWidth={style.width}
                      strokeDasharray={DASH_ARRAY[style.dash]}
                      dot={false}
                    />
                  );
                })}
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Months, {size}</CardTitle>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Month</TableHead>
                <TableHead className="text-right">Peak without</TableHead>
                <TableHead className="text-right">Peak with</TableHead>
                {columns.importLimit && <TableHead className="text-right">Over limit</TableHead>}
                {columns.pv && <TableHead className="text-right">PV wasted</TableHead>}
                {columns.bill && <TableHead className="text-right">Demand savings</TableHead>}
                {columns.bill && <TableHead className="text-right">Bill without</TableHead>}
                {columns.bill && <TableHead className="text-right">Bill with</TableHead>}
              </TableRow>
            </TableHeader>
            <TableBody>
              {result.featured_months.map(month => (
                <TableRow key={month.month}>
                  <TableCell>{month.month}</TableCell>
                  <TableCell className="text-right">{formatKw(month.original_peak_kw)}</TableCell>
                  <TableCell className="text-right">{formatKw(month.shaved_peak_kw)}</TableCell>
                  {columns.importLimit && <TableCell className="text-right">{formatKw(month.import_over_limit_kwh, "kWh")}</TableCell>}
                  {columns.pv && <TableCell className="text-right">{formatKw(month.pv_curtailed_kwh, "kWh")}</TableCell>}
                  {columns.bill && <TableCell className="text-right">{formatAmount(month.demand_savings)}</TableCell>}
                  {columns.bill && <TableCell className="text-right">{formatAmount(month.bill_before)}</TableCell>}
                  {columns.bill && <TableCell className="text-right">{formatAmount(month.bill_after)}</TableCell>}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}

function wasted(outcome: SizingSiteOutcome): string {
  if (outcome.pv_curtailed_kwh === null) return "—";
  return `${formatKw(outcome.pv_curtailed_kwh, "kWh")} (${formatPct(outcome.pv_curtailed_pct)})`;
}

function limitsText(importLimit: number | null, exportLimit: number | null, allowedPct: number): string {
  const parts: string[] = [];
  if (importLimit !== null) parts.push(`import at most ${formatKw(importLimit)}`);
  if (exportLimit !== null) {
    parts.push(`export at most ${formatKw(exportLimit)}${allowedPct > 0 ? ` (up to ${formatPct(allowedPct)} of PV may be wasted)` : ""}`);
  }
  return parts.length > 0 ? `Limits: ${parts.join(", ")}.` : "No grid limits given.";
}

/** How the run got to its answer, in four numbered steps with the run's own numbers. */
function Procedure({ result }: { result: SizingResult }) {
  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-base">How this size was chosen</CardTitle>
      </CardHeader>
      <CardContent>
        <ol className="grid gap-4 md:grid-cols-2">
          {procedureSteps(result).map((step, index) => (
            <li key={step.title} className="space-y-1">
              <p className="flex items-center gap-2 text-sm font-medium">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary text-xs text-primary-foreground">{index + 1}</span>
                {step.title}
              </p>
              {step.lines.map(line => <p key={line} className="text-xs text-muted-foreground">{line}</p>)}
            </li>
          ))}
        </ol>
      </CardContent>
    </Card>
  );
}

function MeetsLine({ meets }: { meets: boolean }) {
  return meets ? (
    <p className="flex items-center gap-1.5 text-sm text-emerald-700 dark:text-emerald-400">
      <CheckCircle2 aria-hidden className="h-4 w-4" />Meets the grid limits all year.
    </p>
  ) : (
    <p className="flex items-center gap-1.5 text-sm text-red-600">
      <XCircle aria-hidden className="h-4 w-4" />Doesn't meet the grid limits: try larger sizes.
    </p>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="text-base font-semibold">{value}</p>
    </div>
  );
}
