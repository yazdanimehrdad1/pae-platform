import { describe, expect, it } from 'vitest';
import { exportRequest, trendExportPoints } from '@/features/historian/lib/exportTrends';
import type { Trend } from '@/features/historian/types';

const trend = (id: string, points: string[]): Trend => ({ id, name: `Trend ${id}`, points });

describe('trendExportPoints', () => {
  it('keeps point ids in order, a bit as its whole point once, and counts the site functions left out', () => {
    expect(trendExportPoints(['12', '7:bit3', '12:bit0', 'fn:soc-avg', 'fn:4:power#1', '7'])).toEqual({
      pointIds: [12, 7],
      skippedFunctions: 2,
    });
  });

  it('has nothing to export for a trend of site functions only', () => {
    expect(trendExportPoints(['fn:soc-avg'])).toEqual({ pointIds: [], skippedFunctions: 1 });
  });
});

describe('exportRequest', () => {
  it('sends a preset window as time_range, with the display time zone', () => {
    expect(exportRequest([trend('a', ['1', '2'])], { preset: '1D' }, 'America/Los_Angeles')).toEqual({
      trends: [{ name: 'Trend a', point_ids: [1, 2] }],
      tz: 'America/Los_Angeles',
      time_range: '1D',
    });
  });

  it('sends a custom window as its bounds, and leaves out a trend with no point', () => {
    const request = exportRequest(
      [trend('a', ['fn:soc-avg']), trend('b', ['3'])],
      { startTime: '2026-12-13T00:00:00.000Z', endTime: '2026-12-13T06:00:00.000Z' },
      'UTC',
    );
    expect(request).toEqual({
      trends: [{ name: 'Trend b', point_ids: [3] }],
      tz: 'UTC',
      start_time: '2026-12-13T00:00:00.000Z',
      end_time: '2026-12-13T06:00:00.000Z',
    });
  });

  it('is null when no chosen trend has a point', () => {
    expect(exportRequest([trend('a', [])], { preset: '1H' }, 'UTC')).toBeNull();
    expect(exportRequest([], { preset: '1H' }, 'UTC')).toBeNull();
  });
});
