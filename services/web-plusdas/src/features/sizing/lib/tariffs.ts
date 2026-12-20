// Tariffs on the Sizing page: a flat tariff typed by hand, a short description of any tariff,
// the out-of-date status of an imported one, and rate search results grouped by utility. Pure.
import type { TariffBody, TariffRateTier } from '@/api/types/optimizer';
import type { UtilityRateStatus, UtilityRateSummary } from '@/api/types/utilityRates';

const ALL_ZERO = Array.from({ length: 12 }, () => Array.from({ length: 24 }, () => 0));

export interface FlatTariffInput {
  utility: string;
  demandPerKwMonth: number;
  energyPerKwh: number;
  exportPerKwh: number;
}

/** One energy price and one demand charge on the month's peak, every hour of the year. */
export function flatTariffBody({ utility, demandPerKwMonth, energyPerKwh, exportPerKwh }: FlatTariffInput): TariffBody {
  return {
    utility: utility.trim(),
    rate_name: 'Flat (entered by hand)',
    energy: { periods: [[{ rate: energyPerKwh, adjustment: 0 }]], schedule: { weekday: ALL_ZERO, weekend: ALL_ZERO } },
    flat_demand: { periods: [[{ rate: demandPerKwMonth, adjustment: 0 }]], months: Array.from({ length: 12 }, () => 0) },
    export_price_per_kwh: exportPerKwh,
  };
}

const price = (tier: TariffRateTier) => tier.rate + tier.adjustment;
const money = new Intl.NumberFormat(undefined, { maximumFractionDigits: 4 });

function priceRange(periods: TariffRateTier[][]): string {
  const prices = periods.flat().map(price);
  const low = Math.min(...prices);
  const high = Math.max(...prices);
  return low === high ? money.format(low) : `${money.format(low)}–${money.format(high)}`;
}

const periodCount = (count: number) => (count === 1 ? '1 period' : `${count} time-of-use periods`);

/** A few lines saying what a tariff charges, for a preview. */
export function describeTariff(body: TariffBody): string[] {
  const lines: string[] = [];
  if (body.energy) lines.push(`Energy: ${priceRange(body.energy.periods)} per kWh (${periodCount(body.energy.periods.length)})`);
  if (body.demand) lines.push(`Time-of-use demand: ${priceRange(body.demand.periods)} per ${body.demand.unit ?? 'kW'} (${periodCount(body.demand.periods.length)})`);
  if (body.flat_demand) lines.push(`Demand on the month's peak: ${priceRange(body.flat_demand.periods)} per ${body.flat_demand.unit ?? 'kW'}`);
  if (body.fixed_charge) lines.push(`Fixed charge: ${money.format(body.fixed_charge.amount)} per ${body.fixed_charge.per}`);
  if (!body.demand && !body.flat_demand) lines.push('No demand charge: peak shaving can only change energy cost.');
  if (body.unsupported && body.unsupported.length > 0) lines.push(`Left out of the bill: ${body.unsupported.join(', ')}`);
  return lines;
}

export type StatusTone = 'ok' | 'warning' | 'error';

/** What the rate database says about an imported tariff's rate. */
export function rateStatusText(status: UtilityRateStatus): { text: string; tone: StatusTone } {
  if (!status.found) return { text: 'No longer in the rate database', tone: 'error' };
  const successors = status.superseded_by ?? [];
  if (successors.length > 0) return { text: `Replaced by ${successors.map(rate => rate.name).join(', ')}`, tone: 'warning' };
  if (status.ended) {
    const date = status.end_date ? status.end_date.slice(0, 10) : '';
    return { text: `Ended ${date}`.trim(), tone: 'warning' };
  }
  return { text: 'Current', tone: 'ok' };
}

/** Search results by utility (A-Z), each utility's rates by name; `filter` matches either. */
export function groupByUtility(items: UtilityRateSummary[], filter = ''): [string, UtilityRateSummary[]][] {
  const needle = filter.trim().toLowerCase();
  const groups = new Map<string, UtilityRateSummary[]>();
  for (const item of items) {
    if (needle && !`${item.utility} ${item.name}`.toLowerCase().includes(needle)) continue;
    const group = groups.get(item.utility) ?? [];
    group.push(item);
    groups.set(item.utility, group);
  }
  return [...groups.entries()]
    .sort(([first], [second]) => first.localeCompare(second))
    .map(([utility, rates]) => [utility, [...rates].sort((first, second) => first.name.localeCompare(second.name))]);
}

/** The charges of a tariff: a library version's body, or a utility rate before it is imported
 * (both carry the same charge shapes). */
export type TariffCharges = Pick<
  TariffBody,
  'energy' | 'demand' | 'flat_demand' | 'fixed_charge' | 'minimum_charge' | 'net_metering' | 'comments' | 'unsupported'
> & { export_price_per_kwh?: number };

export interface TierRow {
  period: number; // 0-based, as the schedules number them
  tier: number; // 1-based
  price: number; // rate + adjustment
  upTo: number | null; // the tier's upper limit, null for the last
  unit: string | null;
  sell: number | null;
}

/** One row per period and tier, for a price table. */
export function tierRows(periods: TariffRateTier[][]): TierRow[] {
  return periods.flatMap((tiers, period) =>
    tiers.map((tier, index) => ({
      period,
      tier: index + 1,
      price: price(tier),
      upTo: tier.max_units ?? null,
      unit: tier.unit ?? null,
      sell: tier.sell ?? null,
    })),
  );
}

/** The periods a schedule actually uses, in order. */
export function periodsUsed(schedule: { weekday: number[][]; weekend: number[][] }): number[] {
  return [...new Set([...schedule.weekday.flat(), ...schedule.weekend.flat()])].sort((first, second) => first - second);
}
