import { describe, expect, it } from 'vitest';
import type { EdgeCollector, EdgeDeviceHealth, EdgePollPlan } from '@/api/types/edgeCollectors';
import {
  EDGE_OFFLINE_AFTER_MS, EDGE_STATUS_STALE_AFTER_MS, deviceHealthOf, devicesOnBox, edgeConnection, isPlanCurrent,
} from '@/features/sites/lib/edgeCollectors';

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

describe('devicesOnBox', () => {
  const plan: EdgePollPlan = {
    site_id: 1001, fingerprint: '2@x',
    devices: [10, 20, 30].map(deviceId => ({
      device_id: deviceId, name: `device-${deviceId}`, host: '10.0.0.5', port: 502, server_address: 1, timeout: null,
      modbus_address_mode: 'zero_based' as const, scan_ranges: { holding: [], input: [], coils: [] }, points: [],
    })),
  };
  const health = (deviceId: number, state: EdgeDeviceHealth['state'], reportedAgoMs: number): EdgeDeviceHealth => ({
    device_id: deviceId, device_name: `device-${deviceId}`, state, checked_at: NOW.toISOString(),
    last_ok_at: null, error: state === 'ok' ? null : 'timeout',
    reported_at: new Date(NOW.getTime() - reportedAgoMs).toISOString(),
  });

  it('shows each planned device as reported, stale, or not reported', () => {
    const devices = devicesOnBox(
      plan, [health(10, 'partial', 60_000), health(20, 'ok', EDGE_STATUS_STALE_AFTER_MS + 1)], NOW,
    );
    expect(devices.map(device => [device.deviceId, device.reading])).toEqual([
      [10, 'partial'], [20, 'stale'], [30, 'not_reported'],
    ]);
    expect(devices[0].error).toBe('timeout');
    expect(devices[0].address).toBe('10.0.0.5:502 (unit 1)');
  });

  it('ignores health for a device no longer in the plan', () => {
    expect(devicesOnBox(plan, [health(99, 'failing', 0)], NOW).map(device => device.reading))
      .toEqual(['not_reported', 'not_reported', 'not_reported']);
  });

  it('reads an absent devices list as empty', () => expect(deviceHealthOf(BASE)).toEqual([]));
});
