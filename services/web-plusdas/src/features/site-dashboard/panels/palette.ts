// Line and number colors when a target has none of its own (the Historian's fallback colors).
export const SERIES_COLORS = [
  "#8B5CF6", "#F59E0B", "#10B981", "#EF4444", "#3B82F6",
  "#F97316", "#06B6D4", "#84CC16", "#EC4899", "#6366F1",
];

export const seriesColor = (index: number) => SERIES_COLORS[index % SERIES_COLORS.length];
