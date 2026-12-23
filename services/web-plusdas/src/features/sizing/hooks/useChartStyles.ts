import { useMemo } from "react";
import { usePreference } from "@/shared/hooks/usePreference";
import { resolveSeriesStyles, sanitizeSeriesStyles, type ResolvedStyle, type SeriesStyle } from "@/shared/lib/seriesStyles";

// The line styles of an Optimizer chart, as in the Historian: each line's colour, dash and width,
// from the chart's defaults overlaid with what the user changed, which is saved as a preference
// (so it follows the user to any browser).

function isStyleMap(value: unknown): value is Record<string, SeriesStyle> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

export interface ChartStyles {
  /** Each line's style as drawn. */
  resolved: Map<string, ResolvedStyle>;
  /** Only what the user changed (what the style popover edits). */
  userStyles: Record<string, SeriesStyle> | undefined;
  setUserStyles: (styles: Record<string, SeriesStyle> | undefined) => void;
}

export function useChartStyles<Key extends string>(
  preferenceKey: string,
  keys: readonly Key[],
  defaults: Record<Key, SeriesStyle>,
): ChartStyles {
  const [stored, setStored] = usePreference<Record<string, SeriesStyle>>(preferenceKey, {}, isStyleMap);
  const userStyles = useMemo(() => sanitizeSeriesStyles(stored), [stored]);
  const resolved = useMemo(
    () => resolveSeriesStyles([...keys], Object.fromEntries(keys.map(key => [key, { ...defaults[key], ...userStyles?.[key] }]))),
    [keys, defaults, userStyles],
  );
  return { resolved, userStyles, setUserStyles: styles => setStored(styles ?? {}) };
}
