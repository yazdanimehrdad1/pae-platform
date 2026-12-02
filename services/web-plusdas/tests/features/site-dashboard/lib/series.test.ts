import { describe, expect, it } from 'vitest';
import type { PointTimeseries } from '@/api/types/historian';
import { forecastWindow, formatTick, RANGE_MS, toSamples } from '@/features/site-dashboard/lib/series';

const series = (values: Array<[string, number | null]>): PointTimeseries => ({
  id: 1, name: 'p', data_type: 'uint16', count: values.length,
  timeseries: values.map(([time, value]) => ({ time, value })),
});

describe('toSamples', () => {
  it('orders samples oldest first and keeps gap markers', () => {
    const samples = toSamples(series([['2026-01-01T00:00:20Z', 3], ['2026-01-01T00:00:10Z', null], ['2026-01-01T00:00:00Z', 1]]));
    expect(samples.map(sample => sample.value)).toEqual([1, null, 3]);
  });

  it('takes one bit of a bitfield value', () => {
    expect(toSamples(series([['2026-01-01T00:00:00Z', 8], ['2026-01-01T00:00:10Z', 7]]), 3).map(sample => sample.value)).toEqual([1, 0]);
  });

  it('is empty without a series', () => {
    expect(toSamples(undefined)).toEqual([]);
  });
});

describe('forecastWindow', () => {
  const now = Date.UTC(2026, 0, 31);

  it('reaches back the range from now', () => {
    expect(forecastWindow('1D', now)).toEqual({ start: new Date(now - RANGE_MS['1D']).toISOString(), end: new Date(now).toISOString() });
  });

  it('asks for at most the last 10 days', () => {
    expect(forecastWindow('3M', now).start).toBe(new Date(now - 10 * 24 * 3_600_000).toISOString());
  });
});

describe('formatTick', () => {
  it('shows the time in the given zone, with the date for long ranges', () => {
    const time = Date.UTC(2026, 8, 26, 21, 5);
    expect(formatTick(time, 'America/Los_Angeles', false)).toBe('14:05');
    expect(formatTick(time, 'UTC', true)).toMatch(/^26 Sept?,? 21:05$/);
  });
});
