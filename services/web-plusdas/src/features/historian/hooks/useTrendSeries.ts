import { useEffect, useMemo, useRef } from "react";
import { isForecastSelection, parseFunctionSelectionId, parseSelectionId } from "@/shared/lib/discretePoints";
import type { TimeWindow } from "../types";
import { latestReadingTime } from "../lib/latestReading";
import { useHistorianSeries } from "./useHistorianSeries";
import { usePointCatalog } from "./usePointCatalog";

/** One trend chart's data: the readings of its selections in `viewWindow`, the site's point
 * catalog, and each selection's unit (from backend-ot's point, or the function's and forecast's own).
 * While `reportsLatest` (not zoomed), every finished fetch reports the newest device reading of
 * the window to `onLatestReading` (null: none). */
export function useTrendSeries(
  siteId: string | null,
  selectedPoints: string[],
  viewWindow: TimeWindow,
  options: { autoRefresh: boolean; forecastAheadHours: number },
  { reportsLatest, onLatestReading }: { reportsLatest: boolean; onLatestReading: (timestamp: number | null) => void },
) {
  // While a new selection or window loads, the hook keeps the last chart: `shownPoints` are its
  // selections (a new one joins when its readings arrive).
  const series = useHistorianSeries(siteId, selectedPoints, viewWindow, options);
  const { lines, shownPoints, isLoading, functionSeries, forecastSeries } = series;
  const { pointsById } = usePointCatalog(siteId);

  // Zoomed, the fetched window is the zoomed one, so its newest reading says nothing about how live
  // the data is: the page keeps the last one reported for the whole window (and while loading).
  const latestReading = useMemo(() => latestReadingTime(lines, shownPoints), [lines, shownPoints]);
  // The callback changes every render (the page binds it to the trend); only new data reports.
  const onLatestReadingRef = useRef(onLatestReading);
  useEffect(() => { onLatestReadingRef.current = onLatestReading; });
  useEffect(() => {
    if (reportsLatest && !isLoading) onLatestReadingRef.current(latestReading);
  }, [latestReading, reportsLatest, isLoading]);

  const unitOf = (key: string): string | null => {
    if (parseFunctionSelectionId(key)) return functionSeries.get(key)?.unit ?? null;
    if (isForecastSelection(key)) return forecastSeries.get(key)?.unit ?? null;
    return pointsById.get(parseSelectionId(key).pointId)?.point.unit ?? null;
  };

  return { ...series, pointsById, unitOf };
}
