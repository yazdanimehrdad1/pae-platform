// The chart colours every page draws with, by name, and the orders each kind of chart takes them
// in. A new chart picks one of these lists (or orders the named colours its own way) instead of
// writing hex codes.

export const CHART_COLORS = {
  violet: "#8B5CF6",
  amber: "#F59E0B",
  emerald: "#10B981",
  red: "#EF4444",
  blue: "#3B82F6",
  orange: "#F97316",
  cyan: "#06B6D4",
  lime: "#84CC16",
  pink: "#EC4899",
  indigo: "#6366F1",
} as const;

const { violet, amber, emerald, red, blue, orange, cyan, lime, pink, indigo } = CHART_COLORS;

/** Lines and numbers that have no colour of their own (Historian, dashboard panels), in order. */
export const SERIES_COLORS: readonly string[] = [violet, amber, emerald, red, blue, orange, cyan, lime, pink, indigo];

/** The `index`th series colour, wrapping around. */
export const seriesColor = (index: number): string => SERIES_COLORS[index % SERIES_COLORS.length];

/** The colour of a line by what it measures (Historian), when it is the first of its quantity. */
export const QUANTITY_COLORS = {
  activePower: "#22C55E",
  reactivePower: "#4B5563",
  apparentPower: blue,
  temperature: orange,
  voltage: "#B91C1C",
  current: "#6D28D9",
} as const;

/** The states of an enum point, in order of their codes (Historian state lanes). */
export const STATE_COLORS: readonly string[] = [blue, emerald, amber, violet, red, cyan, pink, lime];

/** A new threshold step's colour, by how many steps there are already (dashboard thresholds). */
export const THRESHOLD_COLORS: readonly string[] = [emerald, amber, red, blue, violet];
