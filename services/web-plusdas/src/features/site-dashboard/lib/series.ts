import type { RefreshSeconds } from '@/api/types/siteDashboards';
import type { PointTimeseries, TimeRange } from '@/api/types/historian';
import { decodeBit } from '@/shared/lib/discretePoints';
import type { Sample } from './targets';

// How far back each time range reaches (backend-ot resolves a range to a window ending now).
export const RANGE_MS: Record<TimeRange, number> = {
  '1H': 3_600_000, '6H': 6 * 3_600_000, '12H': 12 * 3_600_000,
  '1D': 24 * 3_600_000, '2D': 48 * 3_600_000, '3D': 72 * 3_600_000,
  '1W': 7 * 24 * 3_600_000, '1M': 30 * 24 * 3_600_000, '3M': 90 * 24 * 3_600_000,
};

export const RANGE_LABELS: Record<TimeRange, string> = {
  '1H': 'Last hour', '6H': 'Last 6 hours', '12H': 'Last 12 hours',
  '1D': 'Last 24 hours', '2D': 'Last 2 days', '3D': 'Last 3 days',
  '1W': 'Last 7 days', '1M': 'Last 30 days', '3M': 'Last 90 days',
};

// The forecast keeps 7 days of history and intelli-gateway serves at most 11 days at once.
const MAX_FORECAST_SPAN_MS = 10 * 24 * 3_600_000;

/** The forecast window for a range ending now: at most its last 10 days. */
export function forecastWindow(range: TimeRange, now: number): { start: string; end: string } {
  const start = Math.max(now - RANGE_MS[range], now - MAX_FORECAST_SPAN_MS);
  return { start: new Date(start).toISOString(), end: new Date(now).toISOString() };
}

/** A fetched series as samples, oldest first; a bit target gets that bit (0/1) of each value.
 * Gap markers (null values: an outage) stay, so a chart line breaks there. */
export function toSamples(series: PointTimeseries | undefined, bit?: number | null): Sample[] {
  const samples = (series?.timeseries ?? []).map(entry => {
    const value = entry.value ?? null;
    return {
      time: new Date(entry.time).getTime(),
      value: value === null || bit == null ? value : decodeBit(value, bit),
    };
  });
  return samples.sort((left, right) => left.time - right.time);
}

const tickFormatters = new Map<string, Intl.DateTimeFormat>();

/** A short time-axis label in `timeZone`: "14:05", or "26 Sept, 14:05" when the range spans days. */
export function formatTick(time: number, timeZone: string, withDate: boolean): string {
  const key = `${timeZone}|${withDate}`;
  let formatter = tickFormatters.get(key);
  if (!formatter) {
    formatter = new Intl.DateTimeFormat('en-GB', {
      timeZone, hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
      ...(withDate ? { day: 'numeric', month: 'short' } : {}),
    });
    tickFormatters.set(key, formatter);
  }
  return formatter.format(new Date(time));
}

export const REFRESH_LABELS: Record<RefreshSeconds, string> = {
  0: 'Off', 10: 'Every 10 s', 30: 'Every 30 s', 60: 'Every minute', 300: 'Every 5 min', 900: 'Every 15 min',
};
