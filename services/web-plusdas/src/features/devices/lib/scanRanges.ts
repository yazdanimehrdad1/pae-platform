import type { DeviceScanRanges } from "@/api/types/devices";

// A Modbus device's scan ranges: shown as rows, edited as text, saved (and locked) as numbers.

export type ScanRangeKind = "holding" | "input" | "coils";
export const SCAN_RANGE_KINDS: ScanRangeKind[] = ["holding", "input", "coils"];
export type EditableRange = { start_index: string; count: string };
export type EditableScanRanges = Record<ScanRangeKind, EditableRange[]>;

export interface ScanRangeRow {
  type: string;
  index: number;
  startIndex: number;
  count: number;
  end: number;
}

/** The ranges as table rows (holding, input, coils), with each range's last register. */
export function scanRangeRows(scanRanges: DeviceScanRanges | null | undefined): ScanRangeRow[] {
  if (!scanRanges) return [];
  return SCAN_RANGE_KINDS.flatMap(kind =>
    (scanRanges[kind] ?? []).map((range, index) => ({
      type: kind.charAt(0).toUpperCase() + kind.slice(1),
      index,
      startIndex: range.start_index,
      count: range.count,
      end: range.start_index + range.count - 1,
    })),
  );
}

/** The ranges as an editable draft (text fields); none yet is an empty draft. */
export function toEditableScanRanges(scanRanges: DeviceScanRanges | null | undefined): EditableScanRanges {
  const source = scanRanges ?? { holding: [], input: [], coils: [] };
  const toRows = (kind: ScanRangeKind) =>
    (source[kind] ?? []).map(range => ({ start_index: String(range.start_index), count: String(range.count) }));
  return { holding: toRows("holding"), input: toRows("input"), coils: toRows("coils") };
}

/** Every row has a whole start in 0..65535 and a whole count of at least 1. */
export function isScanRangesDraftValid(draft: EditableScanRanges | null): boolean {
  return !!draft && SCAN_RANGE_KINDS.every(kind => draft[kind].every(row => {
    const start = Number(row.start_index);
    const count = Number(row.count);
    return row.start_index !== "" && row.count !== "" &&
      Number.isInteger(start) && start >= 0 && start <= 65535 &&
      Number.isInteger(count) && count >= 1;
  }));
}

/** A valid draft as the ranges backend-ot takes. */
export function toScanRanges(draft: EditableScanRanges): DeviceScanRanges {
  const toRanges = (kind: ScanRangeKind) =>
    draft[kind].map(row => ({ start_index: Number(row.start_index), count: Number(row.count) }));
  return { holding: toRanges("holding"), input: toRanges("input"), coils: toRanges("coils") };
}
