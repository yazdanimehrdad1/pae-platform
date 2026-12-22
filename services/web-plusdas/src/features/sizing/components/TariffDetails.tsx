import { Fragment, type ReactNode } from "react";
import type { TariffRateTier } from "@/api/types/optimizer";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { seriesColor } from "@/shared/lib/chartPalette";
import { periodsUsed, tierRows, type TariffCharges } from "../lib/tariffs";

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const HOURS = Array.from({ length: 24 }, (_, hour) => hour);
const price = new Intl.NumberFormat(undefined, { maximumFractionDigits: 5 });
const amount = new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 });

/** Every value a tariff bills with: prices by period and tier, when each period applies, and the
 * fixed parts. Read-only. */
export function TariffDetails({ charges }: { charges: TariffCharges }) {
  const { energy, demand, flat_demand: flatDemand } = charges;
  return (
    <div className="space-y-4 text-xs">
      {energy && (
        <Part title="Energy (per kWh)">
          <PriceTable periods={energy.periods} unitLabel="kWh" showSell />
          <ScheduleGrid title="Weekdays" schedule={energy.schedule.weekday} />
          <ScheduleGrid title="Weekends" schedule={energy.schedule.weekend} />
          {energy.fuel_adjustments_monthly && (
            <p>Fuel adjustment per kWh by month: {energy.fuel_adjustments_monthly.map((value, month) => `${MONTHS[month]} ${price.format(value)}`).join(", ")}</p>
          )}
        </Part>
      )}
      {demand && (
        <Part title={`Time-of-use demand (per ${demand.unit ?? "kW"} of each period's peak)`}>
          <PriceTable periods={demand.periods} unitLabel={demand.unit ?? "kW"} />
          <ScheduleGrid title="Weekdays" schedule={demand.schedule.weekday} />
          <ScheduleGrid title="Weekends" schedule={demand.schedule.weekend} />
          {demand.window_minutes && <p>Demand window: {demand.window_minutes} minutes</p>}
        </Part>
      )}
      {flatDemand && (
        <Part title={`Demand on the month's peak (per ${flatDemand.unit ?? "kW"})`}>
          <PriceTable periods={flatDemand.periods} unitLabel={flatDemand.unit ?? "kW"} />
          {flatDemand.periods.length > 1 && (
            <div className="flex flex-wrap gap-1">
              {flatDemand.months.map((period, month) => (
                <span key={MONTHS[month]} className="rounded px-1.5 py-0.5 text-white" style={{ backgroundColor: seriesColor(period) }}>
                  {MONTHS[month]}: P{period}
                </span>
              ))}
            </div>
          )}
        </Part>
      )}
      <Part title="Other charges">
        <ul className="space-y-0.5">
          <li>Fixed charge: {charges.fixed_charge ? `${amount.format(charges.fixed_charge.amount)} per ${charges.fixed_charge.per}` : "none"}</li>
          <li>Minimum charge: {charges.minimum_charge ? `${amount.format(charges.minimum_charge.amount)} per ${charges.minimum_charge.per}` : "none"}</li>
          {charges.export_price_per_kwh !== undefined && (
            <li>Export credit per kWh (where a tier has no sell price): {price.format(charges.export_price_per_kwh)}</li>
          )}
          {charges.net_metering && <li>Net metering: {charges.net_metering}</li>}
        </ul>
      </Part>
      {(charges.unsupported ?? []).length > 0 && (
        <p className="text-amber-700 dark:text-amber-400">Not billed by the sizing tool: {(charges.unsupported ?? []).join(", ")}</p>
      )}
      {(charges.comments ?? []).length > 0 && (
        <Part title="Notes from the rate database">
          <ul className="list-disc space-y-0.5 pl-4 text-muted-foreground">
            {(charges.comments ?? []).map(comment => <li key={comment}>{comment}</li>)}
          </ul>
        </Part>
      )}
    </div>
  );
}

function Part({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="space-y-2">
      <p className="font-medium">{title}</p>
      {children}
    </div>
  );
}

function PriceTable({ periods, unitLabel, showSell = false }: { periods: TariffRateTier[][]; unitLabel: string; showSell?: boolean }) {
  const rows = tierRows(periods);
  const tiered = rows.some(row => row.upTo !== null);
  return (
    <div className="overflow-x-auto">
      <Table className="text-xs">
        <TableHeader>
          <TableRow>
            <TableHead className="h-7">Period</TableHead>
            {tiered && <TableHead className="h-7">Tier</TableHead>}
            {tiered && <TableHead className="h-7 text-right">Up to</TableHead>}
            <TableHead className="h-7 text-right">Price per {unitLabel}</TableHead>
            {showSell && <TableHead className="h-7 text-right">Sell</TableHead>}
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map(row => (
            <TableRow key={`${row.period}-${row.tier}`}>
              <TableCell className="py-1"><PeriodChip period={row.period} /></TableCell>
              {tiered && <TableCell className="py-1">{row.tier}</TableCell>}
              {tiered && <TableCell className="py-1 text-right">{row.upTo === null ? "—" : `${amount.format(row.upTo)} ${row.unit ?? ""}`}</TableCell>}
              <TableCell className="py-1 text-right">{price.format(row.price)}</TableCell>
              {showSell && <TableCell className="py-1 text-right">{row.sell === null ? "—" : price.format(row.sell)}</TableCell>}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

function PeriodChip({ period }: { period: number }) {
  return (
    <span className="inline-flex items-center gap-1">
      <span className="inline-block h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: seriesColor(period) }} />
      P{period}
    </span>
  );
}

/** Which period applies at each hour (columns) of each month (rows). */
function ScheduleGrid({ title, schedule }: { title: string; schedule: number[][] }) {
  if (periodsUsed({ weekday: schedule, weekend: [] }).length <= 1) return <p className="text-muted-foreground">{title}: one period all day, every month.</p>;
  return (
    <div className="overflow-x-auto">
      <p className="mb-1 text-muted-foreground">{title}</p>
      <div className="grid w-max grid-cols-[2.5rem_repeat(24,1.1rem)] gap-px">
        <span />
        {HOURS.map(hour => <span key={hour} className="text-center text-[10px] text-muted-foreground">{hour % 3 === 0 ? hour : ""}</span>)}
        {schedule.map((hours, month) => (
          <Fragment key={MONTHS[month]}>
            <span className="text-[10px] leading-4 text-muted-foreground">{MONTHS[month]}</span>
            {hours.map((period, hour) => (
              <span
                key={hour}
                title={`${MONTHS[month]} ${hour}:00–${hour + 1}:00, P${period}`}
                className="h-4 rounded-[2px]"
                style={{ backgroundColor: seriesColor(period) }}
              />
            ))}
          </Fragment>
        ))}
      </div>
    </div>
  );
}
