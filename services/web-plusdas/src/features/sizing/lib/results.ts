// Formatting a sizing result for the page. Pure: no React.
import type { SizingCandidateResult, SizingDayProfile, SizingResult } from '@/api/types/optimizer';

const amount = new Intl.NumberFormat(undefined, { maximumFractionDigits: 0 });
const power = new Intl.NumberFormat(undefined, { maximumFractionDigits: 1 });

const share = new Intl.NumberFormat(undefined, { maximumFractionDigits: 1 });

/** A money amount without a currency: the user entered the prices in their own. '—' when the
 * study has no inputs for it. */
export function formatAmount(value: number | null | undefined): string {
  return value === null || value === undefined ? '—' : amount.format(value);
}

export function formatKw(value: number | null | undefined, unit = 'kW'): string {
  return value === null || value === undefined ? '—' : `${power.format(value)} ${unit}`;
}

export function formatPct(value: number | null | undefined): string {
  return value === null || value === undefined ? '—' : `${share.format(value)}%`;
}

export function formatHours(value: number | null | undefined): string {
  return value === null || value === undefined ? '—' : `${share.format(value)} h`;
}

/** What the headline says the featured size is. */
export function featuredTitle(result: SizingResult): string {
  if (result.recommended_index !== null) return 'Smallest size that meets the limits';
  if (result.limits && (result.limits.import_limit_kw !== null || result.limits.export_limit_kw !== null)) {
    return 'No size tried meets the limits; the closest';
  }
  if (result.best_npv_index !== null) return 'Best value (highest NPV)';
  return result.baseline.pv_kwh !== null ? 'Most PV used on site' : 'Largest peak reduction';
}

/** Which optional columns a result has data for. */
export function resultColumns(result: SizingResult) {
  const candidates: SizingCandidateResult[] = result.candidates;
  const limits = result.limits;
  return {
    importLimit: limits?.import_limit_kw !== null && limits?.import_limit_kw !== undefined,
    limits: limits !== null && (limits.import_limit_kw !== null || limits.export_limit_kw !== null),
    pv: result.baseline.pv_kwh !== null,
    capex: candidates.some(candidate => candidate.capex !== null),
    bill: result.annual_bill_before !== null,
    npv: candidates.some(candidate => candidate.npv !== null),
  };
}

export function formatYears(value: number | null | undefined): string {
  return value === null || value === undefined ? 'never' : `${value.toFixed(1)} yr`;
}

/** The lines of the result's day chart, named as its rows' fields. */
export type PeakDayChartKey = 'original' | 'shaved' | 'pv' | 'soc';

export const PEAK_DAY_CHART_KEYS: readonly PeakDayChartKey[] = ['original', 'shaved', 'pv', 'soc'];

export const PEAK_DAY_CHART_LABELS: Record<PeakDayChartKey, string> = {
  original: 'Without battery',
  shaved: 'With battery',
  pv: 'PV',
  soc: 'SOC',
};

export interface PeakDayRow {
  time: string; // HH:MM in the billing time zone
  original: number;
  shaved: number;
  soc: number;
  pv?: number;
}

export function peakDayRows(day: SizingDayProfile, timeZone: string): PeakDayRow[] {
  const clock = new Intl.DateTimeFormat('en-GB', { timeZone, hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
  return day.times.map((time, index) => ({
    time: clock.format(new Date(time)),
    original: Math.round(day.original_kw[index] * 10) / 10,
    shaved: Math.round(day.shaved_kw[index] * 10) / 10,
    soc: Math.round(day.soc_pct[index]),
    ...(day.pv_kw ? { pv: Math.round(day.pv_kw[index] * 10) / 10 } : {}),
  }));
}
