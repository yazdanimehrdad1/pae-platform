import type { HistorianExportRequest } from '@/api/types/historian';
import { parseFunctionSelectionId, parseSelectionId } from '@/shared/lib/discretePoints';
import type { TimeWindow, Trend } from '../types';

// What Export Data sends: each chosen trend's points (a bit of a bitfield point exports the whole
// point, once), over the page's time window, in the display time zone. Site functions are computed
// for a chart only, so they are left out, and the dialog says how many.

export interface TrendExportPoints {
  pointIds: number[];
  /** Site-function selections the export leaves out. */
  skippedFunctions: number;
}

export function trendExportPoints(selections: string[]): TrendExportPoints {
  const pointIds: number[] = [];
  let skippedFunctions = 0;
  for (const selection of selections) {
    if (parseFunctionSelectionId(selection)) {
      skippedFunctions += 1;
      continue;
    }
    const pointId = Number(parseSelectionId(selection).pointId);
    if (Number.isInteger(pointId) && !pointIds.includes(pointId)) pointIds.push(pointId);
  }
  return { pointIds, skippedFunctions };
}

/** The request for these trends (those with no point to export are left out; none: null). */
export function exportRequest(trends: Trend[], timeWindow: TimeWindow, timeZone: string): HistorianExportRequest | null {
  const exportTrends = trends
    .map(trend => ({ name: trend.name, point_ids: trendExportPoints(trend.points).pointIds }))
    .filter(trend => trend.point_ids.length > 0);
  if (exportTrends.length === 0) return null;
  const window = 'preset' in timeWindow
    ? { time_range: timeWindow.preset }
    : { start_time: timeWindow.startTime, end_time: timeWindow.endTime };
  return { trends: exportTrends, tz: timeZone, ...window };
}
