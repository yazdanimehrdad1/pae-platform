import { QUANTITY_COLORS, SERIES_COLORS } from "@/shared/lib/chartPalette";
import { isForecastSelection } from "@/shared/lib/discretePoints";

// How each signal of a trend is drawn: colour, line style and width. A trend stores only what the
// user changed (`SeriesStyle`, every field optional); the rest comes from the defaults below.

export type LineDash = "solid" | "dashed" | "dotted";

export const LINE_DASH_LABELS: Record<LineDash, string> = {
  solid: "Solid",
  dashed: "Dashed",
  dotted: "Dotted",
};

/** The SVG stroke-dasharray of each line style. */
export const DASH_ARRAY: Record<LineDash, string | undefined> = {
  solid: undefined,
  dashed: "6 3",
  dotted: "2 3",
};

export const LINE_WIDTHS = [1, 2, 3] as const;
export type LineWidth = (typeof LINE_WIDTHS)[number];

const DEFAULT_LINE_WIDTH: LineWidth = 2;

/** What the user changed for one signal; a missing field uses the default. */
export interface SeriesStyle {
  color?: string;
  dash?: LineDash;
  width?: LineWidth;
}

export interface ResolvedStyle {
  color: string;
  dash: LineDash;
  width: LineWidth;
}

// A signal's default colour comes from what it measures, read from its unit (backend-ot's point
// metadata, or the forecast's and the site function's own unit), never from its name: the first
// signal of a quantity takes the quantity's colour (QUANTITY_COLORS), the rest, and signals of any
// other unit, the series palette. backend-ot doesn't say which phase a point measures, so the
// phases of a voltage or current share one colour (see docs/backend-gaps.md).
type Quantity = keyof typeof QUANTITY_COLORS;

const UNITS_BY_QUANTITY: Record<Quantity, readonly string[]> = {
  activePower: ["w", "kw", "mw", "gw"],
  reactivePower: ["var", "kvar", "mvar"],
  apparentPower: ["va", "kva", "mva"],
  temperature: ["°c", "°f", "degc", "degf", "℃", "℉"],
  voltage: ["v", "kv", "mv"],
  current: ["a", "ka", "ma"],
};

/** The colour of the quantity a unit measures; null for any other unit (kWh, %, Hz, none...). */
function quantityColor(unit: string | null | undefined): string | null {
  const normalizedUnit = unit?.trim().toLowerCase();
  if (!normalizedUnit) return null;
  const quantity = (Object.keys(UNITS_BY_QUANTITY) as Quantity[]).find(candidate => UNITS_BY_QUANTITY[candidate].includes(normalizedUnit));
  return quantity ? QUANTITY_COLORS[quantity] : null;
}

/** A distinct colour per key, never one of `reservedColors` (the colours the user picked). */
function getColorsForKeys(selectedKeys: string[], unitOf: (key: string) => string | null | undefined, reservedColors: Iterable<string>): string[] {
  const colors: (string | null)[] = [];
  const usedColors = new Set<string>([...reservedColors].map(color => color.toUpperCase()));
  const fallbackPool = [...SERIES_COLORS];

  selectedKeys.forEach(key => {
    const color = quantityColor(unitOf(key));
    if (color && !usedColors.has(color)) {
      colors.push(color);
      usedColors.add(color);
    } else {
      colors.push(null);
    }
  });

  colors.forEach((color, index) => {
    if (!color) {
      let found = false;
      for (const candidateColor of fallbackPool) {
        if (!usedColors.has(candidateColor)) {
          colors[index] = candidateColor;
          usedColors.add(candidateColor);
          found = true;
          break;
        }
      }
      if (!found) {
        let attempts = 0;
        let uniqueColor: string;
        do {
          const hash = selectedKeys[index].split('').reduce((acc, char) => acc + char.charCodeAt(0), index + attempts);
          const hue = (hash * 137.508) % 360;
          uniqueColor = `hsl(${hue}, 70%, 50%)`;
          attempts++;
        } while (usedColors.has(uniqueColor) && attempts < 100);
        colors[index] = uniqueColor;
        usedColors.add(uniqueColor);
      }
    }
  });

  return colors as string[];
}

/** Each key's style: the user's choices, else the defaults (a PV forecast is dashed, the rest solid;
 * width 2; an automatic colour that differs from every other line's, by its unit when `unitOf`
 * knows it). */
export function resolveSeriesStyles(
  keys: string[],
  overrides: Record<string, SeriesStyle> = {},
  unitOf: (key: string) => string | null | undefined = () => null,
): Map<string, ResolvedStyle> {
  const pickedColors = keys.map(key => overrides[key]?.color).filter((color): color is string => Boolean(color));
  const autoKeys = keys.filter(key => !overrides[key]?.color);
  const autoColors = getColorsForKeys(autoKeys, unitOf, pickedColors);
  const autoColorOf = new Map(autoKeys.map((key, index) => [key, autoColors[index]]));
  return new Map(keys.map(key => {
    const override = overrides[key] ?? {};
    const defaultDash: LineDash = isForecastSelection(key) ? "dashed" : "solid";
    return [key, {
      // A key without a picked colour is an auto key, so it has an auto colour.
      color: override.color ?? autoColorOf.get(key)!,
      dash: override.dash ?? defaultDash,
      width: override.width ?? DEFAULT_LINE_WIDTH,
    }];
  }));
}

const HEX_COLOR = /^#[0-9a-fA-F]{6}$/;
const HSL_COLOR = /^hsl\(\s*([\d.]+),\s*([\d.]+)%,\s*([\d.]+)%\s*\)$/;

/** A colour as `#rrggbb` (what a colour input takes): hex as is, an automatic `hsl(...)` converted. */
export function toHexColor(color: string): string {
  if (HEX_COLOR.test(color)) return color.toLowerCase();
  const match = HSL_COLOR.exec(color);
  if (!match) return "#000000";
  const [hue, saturation, lightness] = [Number(match[1]), Number(match[2]) / 100, Number(match[3]) / 100];
  const chroma = saturation * Math.min(lightness, 1 - lightness);
  const channel = (offset: number) => {
    const sector = (offset + hue / 30) % 12;
    const value = lightness - chroma * Math.max(-1, Math.min(sector - 3, 9 - sector, 1));
    return Math.round(value * 255).toString(16).padStart(2, "0");
  };
  return `#${channel(0)}${channel(8)}${channel(4)}`;
}

function isLineDash(value: unknown): value is LineDash {
  return typeof value === "string" && value in LINE_DASH_LABELS;
}

function isLineWidth(value: unknown): value is LineWidth {
  return (LINE_WIDTHS as readonly unknown[]).includes(value);
}

/** The valid part of stored styles: bad fields are dropped, and entries left empty with them.
 * Undefined when nothing valid remains. */
export function sanitizeSeriesStyles(value: unknown): Record<string, SeriesStyle> | undefined {
  if (!value || typeof value !== "object" || Array.isArray(value)) return undefined;
  const styles: Record<string, SeriesStyle> = {};
  for (const [key, raw] of Object.entries(value as Record<string, unknown>)) {
    if (!raw || typeof raw !== "object") continue;
    const { color, dash, width } = raw as Record<string, unknown>;
    const style: SeriesStyle = {};
    if (typeof color === "string" && HEX_COLOR.test(color)) style.color = color;
    if (isLineDash(dash)) style.dash = dash;
    if (isLineWidth(width)) style.width = width;
    if (Object.keys(style).length > 0) styles[key] = style;
  }
  return Object.keys(styles).length > 0 ? styles : undefined;
}

/** `styles` without the keys no longer in `keys`; undefined when none is left. */
export function pruneSeriesStyles(styles: Record<string, SeriesStyle> | undefined, keys: string[]): Record<string, SeriesStyle> | undefined {
  if (!styles) return undefined;
  const kept = Object.fromEntries(Object.entries(styles).filter(([key]) => keys.includes(key)));
  return Object.keys(kept).length > 0 ? kept : undefined;
}
