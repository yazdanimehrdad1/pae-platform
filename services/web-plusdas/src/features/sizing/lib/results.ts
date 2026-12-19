// Formatting a sizing result for the page. Pure: no React.
import type { SizingDayProfile } from '@/api/types/optimizer';

const amount = new Intl.NumberFormat(undefined, { maximumFractionDigits: 0 });
const power = new Intl.NumberFormat(undefined, { maximumFractionDigits: 1 });

/** A money amount without a currency: the user entered the prices in their own. */
export function formatAmount(value: number): string {
  return amount.format(value);
}

export function formatKw(value: number, unit = 'kW'): string {
  return `${power.format(value)} ${unit}`;
}

export function formatYears(value: number | null | undefined): string {
  return value === null || value === undefined ? 'never' : `${value.toFixed(1)} yr`;
}

export interface PeakDayRow {
  time: string; // HH:MM in the billing time zone
  original: number;
  shaved: number;
  soc: number;
}

export function peakDayRows(day: SizingDayProfile, timeZone: string): PeakDayRow[] {
  const clock = new Intl.DateTimeFormat('en-GB', { timeZone, hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
  return day.times.map((time, index) => ({
    time: clock.format(new Date(time)),
    original: Math.round(day.original_kw[index] * 10) / 10,
    shaved: Math.round(day.shaved_kw[index] * 10) / 10,
    soc: Math.round(day.soc_pct[index]),
  }));
}
