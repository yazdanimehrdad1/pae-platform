import { describe, expect, it } from 'vitest';
import type { EdgeCollector } from '@/api/types/edgeCollectors';
import { EDGE_OFFLINE_AFTER_MS, edgeConnection, isPlanCurrent } from '@/features/sites/lib/edgeCollectors';

const NOW = new Date('2026-12-08T12:00:00Z');
const BASE: EdgeCollector = {
  site_id: 1001, name: 'box', token_prefix: 'pae_edge_abcd', aggregator_host: null, aggregator_port: 502,
  last_seen_at: null, software_version: null, last_fingerprint: null, current_fingerprint: '2@x',
  queue_depth: null, last_reading_at: null, created_at: '2026-12-08T00:00:00Z', updated_at: '2026-12-08T00:00:00Z',
};
const seenAgo = (ms: number): EdgeCollector => ({ ...BASE, last_seen_at: new Date(NOW.getTime() - ms).toISOString() });

describe('edgeConnection', () => {
  it('is never before the first call', () => expect(edgeConnection(BASE, NOW)).toBe('never'));
  it('is online within the window', () => expect(edgeConnection(seenAgo(EDGE_OFFLINE_AFTER_MS), NOW)).toBe('online'));
  it('is offline after it', () => expect(edgeConnection(seenAgo(EDGE_OFFLINE_AFTER_MS + 1), NOW)).toBe('offline'));
});

describe('isPlanCurrent', () => {
  it('compares the fingerprints as strings', () => {
    expect(isPlanCurrent({ ...BASE, last_fingerprint: '2@x' })).toBe(true);
    expect(isPlanCurrent({ ...BASE, last_fingerprint: '1@x' })).toBe(false);
  });
});
