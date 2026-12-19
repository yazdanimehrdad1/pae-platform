import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { SizingResult } from "@/api/types/optimizer";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { CHART_COLORS } from "@/shared/lib/chartPalette";
import { cn } from "@/lib/utils";
import { formatAmount, formatKw, formatYears, peakDayRows } from "../lib/results";

/** The stored result of a run: the recommended size, every candidate, the months and the peak day. */
export function SizingResults({ result }: { result: SizingResult }) {
  const best = result.candidates[result.best_index];
  const quality = result.data_quality;
  const day = result.best_peak_day ? peakDayRows(result.best_peak_day, result.timezone) : [];

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Recommended: {formatKw(best.power_kw)} / {formatKw(best.energy_kwh, "kWh")}</CardTitle>
          <CardDescription>The highest NPV of the {result.candidates.length} sizes tried{result.candidates_suggested ? " (suggested from the peak)" : ""}.</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 text-sm sm:grid-cols-3 xl:grid-cols-6">
          <Stat label="Capex" value={formatAmount(best.capex)} />
          <Stat label="Net savings, year 1" value={formatAmount(best.first_year_net_savings)} />
          <Stat label="NPV" value={formatAmount(best.npv)} />
          <Stat label="Simple payback" value={formatYears(best.simple_payback_years)} />
          <Stat label="Avg peak cut" value={formatKw(best.average_peak_reduction_kw)} />
          <Stat label="Cycles / year" value={best.cycles_per_year.toFixed(0)} />
        </CardContent>
      </Card>

      {(result.notes.length > 0 || quality.warnings.length > 0) && (
        <ul className="list-disc space-y-1 pl-5 text-xs text-muted-foreground">
          {[...quality.warnings, ...result.notes].map(note => <li key={note}>{note}</li>)}
        </ul>
      )}

      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Sizes compared</CardTitle>
          <CardDescription>
            Data: {quality.days.toFixed(0)} days, peak {formatKw(quality.peak_kw)}, {quality.missing_pct.toFixed(1)}% of slots filled in. Billing months in {result.timezone}.
          </CardDescription>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Power</TableHead>
                <TableHead>Energy</TableHead>
                <TableHead className="text-right">Capex</TableHead>
                <TableHead className="text-right">Demand savings / yr</TableHead>
                <TableHead className="text-right">Energy cost change / yr</TableHead>
                <TableHead className="text-right">NPV</TableHead>
                <TableHead className="text-right">Payback</TableHead>
                <TableHead className="text-right">Cycles / yr</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {result.candidates.map((candidate, index) => (
                <TableRow key={`${candidate.power_kw}-${candidate.energy_kwh}`} className={cn(index === result.best_index && "bg-emerald-500/10 font-medium")}>
                  <TableCell>{formatKw(candidate.power_kw)}</TableCell>
                  <TableCell>{formatKw(candidate.energy_kwh, "kWh")}</TableCell>
                  <TableCell className="text-right">{formatAmount(candidate.capex)}</TableCell>
                  <TableCell className="text-right">{formatAmount(candidate.annual_demand_savings)}</TableCell>
                  <TableCell className="text-right">{formatAmount(candidate.annual_energy_cost_change)}</TableCell>
                  <TableCell className="text-right">{formatAmount(candidate.npv)}</TableCell>
                  <TableCell className="text-right">{formatYears(candidate.simple_payback_years)}</TableCell>
                  <TableCell className="text-right">{candidate.cycles_per_year.toFixed(0)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>

      {result.best_peak_day && (
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Peak day, {result.best_peak_day.date}</CardTitle>
            <CardDescription>Grid import without and with the recommended battery, and its state of charge.</CardDescription>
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
                <Line yAxisId="kw" type="stepAfter" dataKey="original" name="Without battery" stroke={CHART_COLORS.red} dot={false} />
                <Line yAxisId="kw" type="stepAfter" dataKey="shaved" name="With battery" stroke={CHART_COLORS.emerald} dot={false} />
                <Line yAxisId="soc" type="monotone" dataKey="soc" name="SOC" stroke={CHART_COLORS.blue} strokeDasharray="4 3" dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Monthly peaks (recommended size)</CardTitle>
        </CardHeader>
        <CardContent className="overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Month</TableHead>
                <TableHead className="text-right">Peak without</TableHead>
                <TableHead className="text-right">Peak with</TableHead>
                <TableHead className="text-right">Demand savings</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {result.best_months.map(month => (
                <TableRow key={month.month}>
                  <TableCell>{month.month}</TableCell>
                  <TableCell className="text-right">{formatKw(month.original_peak_kw)}</TableCell>
                  <TableCell className="text-right">{formatKw(month.shaved_peak_kw)}</TableCell>
                  <TableCell className="text-right">{formatAmount(month.demand_savings)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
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
