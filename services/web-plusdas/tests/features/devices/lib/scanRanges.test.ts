import { describe, expect, it } from 'vitest';
import type { DeviceScanRanges } from '@/api/types/devices';
import {
  isScanRangesDraftValid, scanRangeRows, toEditableScanRanges, toScanRanges,
} from '@/features/devices/lib/scanRanges';

const RANGES: DeviceScanRanges = {
  holding: [{ start_index: 0, count: 10 }, { start_index: 100, count: 5 }],
  input: [],
  coils: [{ start_index: 7, count: 1 }],
};

describe('scanRangeRows', () => {
  it('lists holding, input, then coils, with each range’s last register', () => {
    expect(scanRangeRows(RANGES)).toEqual([
      { type: 'Holding', index: 0, startIndex: 0, count: 10, end: 9 },
      { type: 'Holding', index: 1, startIndex: 100, count: 5, end: 104 },
      { type: 'Coils', index: 0, startIndex: 7, count: 1, end: 7 },
    ]);
  });

  it('has no rows before the device loads', () => {
    expect(scanRangeRows(undefined)).toEqual([]);
    expect(scanRangeRows(null)).toEqual([]);
  });
});

describe('scan ranges draft', () => {
  it('round-trips ranges through the text draft', () => {
    const draft = toEditableScanRanges(RANGES);
    expect(draft.holding[1]).toEqual({ start_index: '100', count: '5' });
    expect(isScanRangesDraftValid(draft)).toBe(true);
    expect(toScanRanges(draft)).toEqual(RANGES);
  });

  it('starts empty when the device has no ranges yet', () => {
    expect(toEditableScanRanges(null)).toEqual({ holding: [], input: [], coils: [] });
  });

  it.each([
    ['an empty start', { start_index: '', count: '1' }],
    ['an empty count', { start_index: '1', count: '' }],
    ['a negative start', { start_index: '-1', count: '1' }],
    ['a start past 65535', { start_index: '65536', count: '1' }],
    ['a fractional start', { start_index: '1.5', count: '1' }],
    ['a zero count', { start_index: '0', count: '0' }],
  ])('refuses %s', (_, row) => {
    expect(isScanRangesDraftValid({ holding: [row], input: [], coils: [] })).toBe(false);
  });

  it('refuses no draft', () => {
    expect(isScanRangesDraftValid(null)).toBe(false);
  });
});
