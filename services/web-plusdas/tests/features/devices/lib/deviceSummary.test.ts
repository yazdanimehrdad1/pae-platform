import { describe, expect, it } from 'vitest';
import type { Device, DeviceRecord } from '@/api/types/devices';
import { deviceSummary } from '@/features/devices/lib/deviceSummary';

const DEVICE: Device = {
  id: '12', name: 'bess-1', type: 'bess', status: 'online', location: '10.0.0.5', lastUpdate: '2026-12-01T00:00:00Z',
  points: ['a', 'b'], make: 'Acme', model: 'B1', serialNumber: 'SN-1', commStatus: 'connected', firmware: '',
  protocol: 'MODBUS', description: '',
  modbusConfig: {
    port: 502, serverAddress: 1, pollEnabled: true, readFromAggregator: false, addressMode: 'zero_based',
    scanRangesLocked: false, scanRanges: null,
  },
};

const RECORD = {
  device_id: 12, name: 'bess-1 (live)', vendor: 'Acme Corp', model: 'B2', type: 'BESS', protocol: 'modbus',
  host: '10.0.0.6', port: 1502, server_address: 3, modbus_address_mode: 'one_based', description: 'Main battery',
  poll_enabled: false, read_from_aggregator: true, scan_ranges_locked: true, updated_at: '2026-12-02T00:00:00Z',
  points: { native: [{}, {}, {}], standardized: [{}], virtual: [] },
} as unknown as DeviceRecord;

describe('deviceSummary', () => {
  it("shows the passed-in device until backend-ot's record loads", () => {
    const summary = deviceSummary(DEVICE, undefined);
    expect(summary).toMatchObject({ name: 'bess-1', make: 'Acme', model: 'B1', isModbus: true });
    expect(summary.sections.Status).toEqual({
      'Last Update': '2026-12-01T00:00:00Z', 'Firmware': '—', 'Points': '2', 'Description': '—',
    });
    expect(summary.sections.Connectivity).toMatchObject({
      'Device IP': '10.0.0.5', 'Communication': 'connected', 'Read Source': 'Device IP (direct)',
      'Port': '502', 'Poll Enabled': 'Yes', 'Scan Ranges Locked': 'No',
    });
  });

  it("prefers backend-ot's record once loaded", () => {
    const summary = deviceSummary(DEVICE, RECORD);
    expect(summary).toMatchObject({ name: 'bess-1 (live)', make: 'Acme Corp', model: 'B2' });
    expect(summary.sections.Status.Points).toBe('4');
    expect(summary.sections.Status.Description).toBe('Main battery');
    expect(summary.sections.Connectivity).toMatchObject({
      'Device IP': '10.0.0.6', 'Communication': 'timeout', 'Read Source': 'Aggregator', 'Port': '1502',
      'Server Address': '3', 'Address Mode': 'one_based', 'Poll Enabled': 'No', 'Scan Ranges Locked': 'Yes',
    });
  });

  it('leaves the Modbus fields out for another protocol', () => {
    const summary = deviceSummary({ ...DEVICE, protocol: 'mqtt', modbusConfig: undefined }, undefined);
    expect(summary.isModbus).toBe(false);
    expect(Object.keys(summary.sections.Connectivity)).toEqual(['Protocol', 'Device IP', 'Communication']);
  });
});
