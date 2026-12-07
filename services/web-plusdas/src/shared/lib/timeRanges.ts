import type { TimeRange } from '@/api/types/historian';

/** How far back each time range preset reaches (backend-ot resolves a preset to a window ending now). */
export const TIME_RANGE_MS: Record<TimeRange, number> = {
  '1H': 3_600_000, '6H': 6 * 3_600_000, '12H': 12 * 3_600_000,
  '1D': 24 * 3_600_000, '2D': 48 * 3_600_000, '3D': 72 * 3_600_000,
  '1W': 7 * 24 * 3_600_000, '1M': 30 * 24 * 3_600_000, '3M': 90 * 24 * 3_600_000,
};

/** The PV forecast keeps 7 days of history and intelli-gateway serves at most 11 days at once: a
 * longer window asks for its last 10 days only (nothing older is stored anyway). */
export const MAX_FORECAST_SPAN_MS = 10 * 24 * 3_600_000;
