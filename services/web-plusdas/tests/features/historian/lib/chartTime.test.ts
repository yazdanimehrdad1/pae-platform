import { describe, expect, it } from 'vitest';
import { formatPhoneTick, formatTimestamp } from '@/features/historian/lib/chartTime';

const HOUR = 3_600_000;
const DAY = 24 * HOUR;
// 2026-12-07 23:30 UTC = 2026-12-08 08:30 in Tokyo.
const INSTANT = Date.UTC(2026, 11, 7, 23, 30);

const time = (timeZone: string) => new Date(INSTANT).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', timeZone });
const date = (timeZone: string) => new Date(INSTANT).toLocaleDateString([], { month: 'short', day: 'numeric', timeZone });

describe('formatTimestamp', () => {
  it('shows date and time in the display zone', () => {
    expect(formatTimestamp(INSTANT, DAY, 'Asia/Tokyo')).toBe(`${date('Asia/Tokyo')} ${time('Asia/Tokyo')}`);
    expect(date('Asia/Tokyo')).not.toBe(date('UTC'));
  });

  it('shows the date alone for a window of 30 days or more', () => {
    expect(formatTimestamp(INSTANT, 30 * DAY, 'UTC')).toBe(date('UTC'));
  });
});

describe('formatPhoneTick', () => {
  it('shows the time alone within two days, the date alone beyond', () => {
    expect(formatPhoneTick(INSTANT, 2 * DAY - 1, 'UTC')).toBe(time('UTC'));
    expect(formatPhoneTick(INSTANT, 2 * DAY, 'UTC')).toBe(date('UTC'));
  });
});
