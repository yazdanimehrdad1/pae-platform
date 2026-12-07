import type { DevicePoint } from "@/api/types/devicePoints";
import type { PointReading } from "@/api/types/powerflow";
import { decodeBit, decodeEnum, isBitfieldPoint, isEnumPoint, sortedBits } from "@/shared/lib/discretePoints";

// Number, reading and date formatting shared by the pages. The pages format numbers in slightly
// different ways on purpose (a report rounds harder than a gauge), so each style has its own
// function here: reuse the one whose output fits, and add a new one rather than change one.

/** Reports: fewer decimals for bigger numbers (1,234 · 12.35 · 0.123), always en-US grouping, an
 * optional unit after a space. Null, undefined or NaN is a dash. */
export function formatMagnitudeValue(value: number | null | undefined, unit?: string | null): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const magnitude = Math.abs(value);
  const maximumFractionDigits = magnitude >= 100 ? 0 : magnitude >= 1 ? 2 : 3;
  const text = value.toLocaleString("en-US", { maximumFractionDigits });
  return unit ? `${text} ${unit}` : text;
}

/** Dashboard stats: exactly `decimals` when given, otherwise fewer decimals as the number grows
 * (0 from 1000, 1 from 100, else 2), in the browser's locale. Null is a dash. */
export function formatStatValue(value: number | null, decimals?: number | null): string {
  if (value === null) return "—";
  if (decimals != null) return value.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  const magnitude = Math.abs(value);
  const automatic = magnitude >= 1000 ? 0 : magnitude >= 100 ? 1 : 2;
  return value.toLocaleString(undefined, { maximumFractionDigits: automatic });
}

/** Single-line diagram values: fixed decimals by size (812 · 68.0 · 4.20), no grouping. */
export function formatFixedByMagnitude(value: number): string {
  const magnitude = Math.abs(value);
  const decimals = magnitude >= 100 ? 0 : magnitude >= 10 ? 1 : 2;
  return value.toFixed(decimals);
}

/** A backend-ot point's reading: an enum's state label, a bitfield in hex (its set bits as the
 * title), else the number (10 significant digits). Null is a dash. */
export function formatPointReading(point: DevicePoint, value: number | null): { text: string; title?: string } {
  if (value === null) return { text: "—" };
  if (isEnumPoint(point)) return { text: decodeEnum(value, point.enum_detail), title: String(value) };
  if (isBitfieldPoint(point)) {
    const setBits = sortedBits(point.bitfield_detail).filter(definition => decodeBit(value, definition.bit) === 1);
    return {
      text: `0x${Math.round(value).toString(16).toUpperCase()}`,
      title: setBits.length ? setBits.map(definition => `${definition.bit}: ${definition.label}`).join(", ") : "no labelled bit set",
    };
  }
  return { text: String(Number(value.toPrecision(10))) };
}

/** A powerflow simulator reading: enum/bit labels with their code, a number (4 significant digits,
 * whole from 1000) with its unit otherwise. Null is an en dash. */
export function formatSimulatorReading(point: PointReading): string {
  if (point.value == null) return "–";
  if (point.text != null) {
    const code = Number.isInteger(point.value) ? point.value : Math.round(point.value);
    return point.text === "" ? `${code} (none)` : `${point.text} (${code})`;
  }
  const number = Math.abs(point.value) >= 1000 ? Math.round(point.value) : Number(point.value.toPrecision(4));
  return `${number.toLocaleString(undefined, { maximumFractionDigits: 6 })}${point.unit ? ` ${point.unit}` : ""}`;
}

/** An ISO time as a medium date and short time in the browser's zone; null is "Never". Only for
 * times that aren't a site's (those use the site's zone, see useDisplayTimeZone). */
export function formatDateTimeOrNever(value: string | null): string {
  return value ? new Date(value).toLocaleString([], { dateStyle: "medium", timeStyle: "short" }) : "Never";
}
