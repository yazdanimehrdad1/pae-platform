import { useCallback, useEffect, useRef, useState } from "react";
import { getErrorMessage } from "@/api/client";
import { toast } from "@/shared/hooks/useToast";
import type { Trend } from "../types";
import { DEFAULT_AXIS_SCALE, type AxisScale } from "../lib/axes";
import { pruneSeriesStyles, type SeriesStyle } from "@/shared/lib/seriesStyles";
import { useSavedTrends } from "./useSavedTrends";

// How many trends a user may save, and how long a trend's name may be.
export const MAX_TRENDS = 8;
export const MAX_TREND_NAME_LENGTH = 15;

/** The name trimmed, or null (with a toast saying why) when it's empty or too long. */
function checkTrendName(name: string): string | null {
  const trimmedName = name.trim();
  if (!trimmedName) { toast({ title: "Invalid Trend Name", description: "Trend name cannot be empty.", variant: "destructive" }); return null; }
  if (trimmedName.length > MAX_TREND_NAME_LENGTH) { toast({ title: "Trend Name Too Long", description: "Trend name cannot exceed 15 characters.", variant: "destructive" }); return null; }
  return trimmedName;
}

/** The user's saved trends (useSavedTrends) with the current one (the asset tree edits it), and
 * every change the page makes to them. */
export function useTrendCollection() {
  const { trends, setTrends, createTrend, isLoaded } = useSavedTrends();
  const [currentTrendId, setCurrentTrendId] = useState<string>('');

  // Once the saved trends are in: make the first one current (only once).
  const hasPlacedTrendsRef = useRef(false);
  useEffect(() => {
    if (isLoaded && !hasPlacedTrendsRef.current && trends.length > 0) {
      hasPlacedTrendsRef.current = true;
      setCurrentTrendId(trends[0].id);
    }
  }, [isLoaded, trends]);

  const currentTrend = currentTrendId ? trends.find(trend => trend.id === currentTrendId) || null : null;
  const updateTrend = (trendId: string | null, change: (trend: Trend) => Partial<Trend>) =>
    setTrends(previous => previous.map(trend => (trend.id === trendId ? { ...trend, ...change(trend) } : trend)));

  /** Creates a trend and makes it current; false when the name or the count is refused. */
  const addTrend = async (name: string): Promise<boolean> => {
    const trimmedName = checkTrendName(name);
    if (!trimmedName) return false;
    if (trends.length >= MAX_TRENDS) { toast({ title: "Maximum Trends Reached", description: `You can have a maximum of ${MAX_TRENDS} trends.`, variant: "destructive" }); return false; }
    try {
      const newTrend = await createTrend(trimmedName);
      setCurrentTrendId(newTrend.id);
      toast({ title: "Trend Created", description: `Trend "${trimmedName}" has been created successfully.` });
      return true;
    } catch (error) {
      toast({ title: "Trend Not Created", description: getErrorMessage(error), variant: "destructive" });
      return false;
    }
  };

  /** Renames a trend; false when the name is refused. */
  const renameTrend = (trendId: string, name: string): boolean => {
    const trimmedName = checkTrendName(name);
    if (!trimmedName) return false;
    updateTrend(trendId, () => ({ name: trimmedName }));
    toast({ title: "Trend Updated", description: `Trend name has been updated to "${trimmedName}".` });
    return true;
  };

  const deleteTrend = (trendId: string) => {
    const trendName = trends.find(trend => trend.id === trendId)?.name || 'Trend';
    const isDeletingCurrent = currentTrendId === trendId;
    setTrends(previous => {
      const updated = previous.filter(trend => trend.id !== trendId);
      if (isDeletingCurrent && updated.length > 0) setCurrentTrendId(updated[0].id);
      return updated;
    });
    toast({ title: "Trend Deleted", description: `Trend "${trendName}" has been deleted.` });
  };

  const clearTrendPoints = (trendId: string) => {
    const trend = trends.find(candidate => candidate.id === trendId);
    if (!trend) return;
    updateTrend(trendId, () => ({ points: [], styles: undefined }));
    toast({ title: "Points Cleared", description: `All points have been removed from "${trend.name}".` });
  };

  /** Drag and drop: puts the dragged trend where the target is. */
  const moveTrend = (draggedTrendId: string, targetTrendId: string) => {
    setTrends(previous => {
      const reordered = [...previous];
      const draggedIndex = reordered.findIndex(trend => trend.id === draggedTrendId);
      const targetIndex = reordered.findIndex(trend => trend.id === targetTrendId);
      if (draggedIndex === -1 || targetIndex === -1) return previous;
      const [draggedTrend] = reordered.splice(draggedIndex, 1);
      reordered.splice(targetIndex, 0, draggedTrend);
      return reordered;
    });
  };

  /** The asset tree changed the current trend's points (styles of removed points go too). */
  const setCurrentTrendPoints = (points: string[]) =>
    updateTrend(currentTrendId, trend => ({ points, styles: pruneSeriesStyles(trend.styles, points) }));

  /** Every trend without its points: they belonged to the previous site. */
  const clearAllPoints = useCallback(
    () => setTrends(previous => previous.map(trend => ({ ...trend, points: [], styles: undefined }))),
    [setTrends],
  );

  // A trend's axis choice and signal styles are saved with the trend (on the server, like its points).
  const scaleOf = (trendId: string | null): AxisScale => trends.find(trend => trend.id === trendId)?.scale ?? DEFAULT_AXIS_SCALE;
  const setTrendScale = (trendId: string | null, scale: AxisScale) => updateTrend(trendId, () => ({ scale }));
  const stylesOf = (trendId: string | null) => trends.find(trend => trend.id === trendId)?.styles;
  const setTrendStyles = (trendId: string | null, styles: Record<string, SeriesStyle> | undefined) => updateTrend(trendId, () => ({ styles }));

  return {
    trends, currentTrendId, setCurrentTrendId, currentTrend,
    addTrend, renameTrend, deleteTrend, clearTrendPoints, moveTrend, setCurrentTrendPoints, clearAllPoints,
    scaleOf, setTrendScale, stylesOf, setTrendStyles,
  };
}
