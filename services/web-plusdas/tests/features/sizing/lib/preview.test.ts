import { describe, expect, it } from 'vitest';
import type { SizingProfilePreview } from '@/api/types/optimizer';
import { averageDayRows, dataRange, monthRows, peakDayRows } from '@/features/sizing/lib/preview';

const preview: SizingProfilePreview = {
  timezone: 'America/Chicago', start: '2025-01-01T06:00:00Z', end: '2026-01-01T06:00:00Z', days: 365,
  load_kwh: 1, load_peak_kw: 300, load_peak_time: '2025-07-31T22:00:00Z', load_mean_kw: 100, load_missing_pct: 0,
  pv_kwh: 5, pv_peak_kw: 80,
  months: [{ month: '2025-07', load_kwh: 9000, load_peak_kw: 300, pv_kwh: 4000 }],
  typical_days: [{ label: 'All data, weekday', days: 261, load_kw: Array.from({ length: 24 }, (_, hour) => hour), pv_kw: Array(24).fill(1) }],
  peak_day: { date: '2025-07-31', times: ['2025-07-31T22:00:00Z'], load_kw: [300], pv_kw: [10] },
  notes: [],
};

describe('preview rows', () => {
  it('shapes an average day by local hour', () => {
    const rows = averageDayRows(preview.typical_days[0]);
    expect(rows).toHaveLength(24);
    expect(rows[7]).toEqual({ hour: '07:00', load: 7, pv: 1 });
  });

  it('shows the peak day on the study clock', () => {
    expect(peakDayRows(preview)).toEqual([{ time: '17:00', load: 300, pv: 10 }]);
  });

  it('names the data range by its first and last day in the study zone', () => {
    expect(dataRange(preview)).toBe('Jan 1, 2025 – Dec 31, 2025');
  });

  it('names months and leaves PV out without it', () => {
    expect(monthRows(preview)).toEqual([{ month: 'Jul 25', load: 9, peak: 300, pv: 4 }]);
    expect(monthRows({ ...preview, months: [{ ...preview.months[0], pv_kwh: null }] })[0]).not.toHaveProperty('pv');
  });
});
