import { describe, expect, it } from 'vitest';
import type { DevicePointsEntry } from '@/api/types/devices';
import type { DevicePoint } from '@/api/types/devicePoints';
import type { DashboardTarget } from '@/api/types/siteDashboards';
import {
  describeTarget, normalizeThresholds, pointFitsRule, reduceSamples, ruleTakesBits, ruleTakesSeries,
  selectionTarget, targetSelectionId, targetsForSelection, thresholdColor,
} from '@/features/site-dashboard/lib/targets';
import { formatStatValue as formatValue } from '@/shared/lib/format';

const point = (id: number, name: string, extra: Partial<DevicePoint> = {}) => ({ id, name, unit: 'kW', ...extra }) as DevicePoint;

const DEVICES: DevicePointsEntry[] = [{
  deviceId: 3,
  deviceName: 'bess_1',
  deviceType: 'BESS',
  groups: { standardized: [], native: [], virtual: [] },
  points: [point(12, 'active_power'), point(13, 'status', { unit: null, bitfield_detail: { '3': 'Fault' } })],
}];

describe('targets and selection ids', () => {
  const targets: DashboardTarget[] = [
    { kind: 'point', point_id: 12 },
    { kind: 'point', point_id: 13, bit: 3 },
    { kind: 'site_function', function: 'site-poi-power', series_index: 0 },
    { kind: 'site_function', function: 'bess-soc', device_id: 3, series_index: 1 },
    { kind: 'pv_forecast', variable: 'pv_ac_kw' },
    { kind: 'pv_forecast', variable: 'pv_ac_kw', device_id: 7 },
    { kind: 'load_forecast', variable: 'load_kw' },
  ];

  it('gives each target the id the asset tree uses', () => {
    expect(targets.map(targetSelectionId)).toEqual([
      '12', '13:bit3', 'fn:site-poi-power', 'fn:3:bess-soc#1', 'fc:site:pv_ac_kw', 'fc:7:pv_ac_kw', 'lf:site:load_kw',
    ]);
  });

  it('turns every id back into the same target', () => {
    for (const target of targets) {
      const selectionId = targetSelectionId(target);
      expect(targetSelectionId(selectionTarget(selectionId)!)).toBe(selectionId);
    }
  });

  it('refuses an id that is no known kind', () => {
    expect(selectionTarget('nonsense')).toBeNull();
  });

  it('keeps the label and color of targets still selected, in the new order', () => {
    const previous: DashboardTarget[] = [
      { kind: 'point', point_id: 12, label: 'Power', color: '#ff0000' },
      { kind: 'site_function', function: 'site-poi-power', series_index: 0 },
    ];
    expect(targetsForSelection(['fn:site-poi-power', '13:bit3', '12'], previous)).toEqual([
      { kind: 'site_function', function: 'site-poi-power', device_id: null, series_index: 0, label: null, color: null },
      { kind: 'point', point_id: 13, bit: 3 },
      { kind: 'point', point_id: 12, bit: null, label: 'Power', color: '#ff0000' },
    ]);
  });
});

describe('describeTarget', () => {
  it('names a point by device and point, with its unit', () => {
    expect(describeTarget({ kind: 'point', point_id: 12 }, DEVICES)).toEqual({
      label: 'bess_1 · active_power', shortLabel: 'active_power', unit: 'kW', deviceName: 'bess_1', found: true,
    });
  });

  it('names a bit by its label, without a unit', () => {
    expect(describeTarget({ kind: 'point', point_id: 13, bit: 3 }, DEVICES)).toMatchObject({
      label: 'bess_1 · status · Fault', unit: null,
    });
  });

  it('prefers the target\'s own label', () => {
    expect(describeTarget({ kind: 'point', point_id: 12, label: 'Battery power' }, DEVICES).label).toBe('Battery power');
  });

  it('marks a point no longer on the site', () => {
    expect(describeTarget({ kind: 'point', point_id: 99 }, DEVICES)).toMatchObject({ label: 'Point 99', found: false });
  });

  it('names a deleted point from the deleted ones, still not found', () => {
    const former: DevicePointsEntry[] = [
      { ...DEVICES[0], points: [...DEVICES[0].points, point(77, 'frequency', { unit: 'Hz' })] },
      { deviceId: 9, deviceName: 'meter_1', deviceType: 'METER', groups: { standardized: [], native: [], virtual: [] }, points: [] },
    ];
    expect(describeTarget({ kind: 'point', point_id: 77 }, DEVICES, former)).toEqual({
      label: 'bess_1 · frequency (deleted)', shortLabel: 'frequency (deleted)', unit: 'Hz', deviceName: 'bess_1', found: false,
    });
    expect(describeTarget({ kind: 'point', point_id: 77, bit: 2 }, DEVICES, former).label).toBe('bess_1 · frequency · bit 2 (deleted)');
    expect(describeTarget({ kind: 'point', point_id: 78 }, DEVICES, former)).toMatchObject({ label: 'Point 78', found: false });
    expect(describeTarget({ kind: 'pv_forecast', variable: 'pv_ac_kw', device_id: 9 }, DEVICES, former)).toMatchObject({
      label: 'Forecast · meter_1 (deleted) · AC power', found: false,
    });
  });

  it('names forecasts by their variable', () => {
    expect(describeTarget({ kind: 'pv_forecast', variable: 'pv_ac_kw' }, DEVICES).label).toBe('Forecast · PV AC power');
    expect(describeTarget({ kind: 'load_forecast', variable: 'load_kw' }, DEVICES).label).toBe('Forecast · Site load');
  });
});

describe('reduceSamples', () => {
  const samples = [
    { time: 1, value: 4 }, { time: 3, value: null }, { time: 2, value: 10 }, { time: 4, value: 1 },
  ];

  it('reduces over values, skipping gap markers', () => {
    expect(reduceSamples(samples, 'last')).toBe(1);
    expect(reduceSamples(samples, 'min')).toBe(1);
    expect(reduceSamples(samples, 'max')).toBe(10);
    expect(reduceSamples(samples, 'avg')).toBe(5);
  });

  it('is null without a value', () => {
    expect(reduceSamples([{ time: 1, value: null }], 'last')).toBeNull();
    expect(reduceSamples([], 'avg')).toBeNull();
  });
});

describe('thresholds', () => {
  const thresholds = [{ value: 20, color: '#ffff00' }, { value: 80, color: '#ff0000' }];

  it('colors a value by the highest threshold at or below it', () => {
    expect(thresholdColor(10, thresholds)).toBeNull();
    expect(thresholdColor(20, thresholds)).toBe('#ffff00');
    expect(thresholdColor(95, thresholds)).toBe('#ff0000');
    expect(thresholdColor(null, thresholds)).toBeNull();
  });

  it('sorts thresholds, drops empty values and keeps one per value', () => {
    expect(normalizeThresholds([
      { value: 80, color: '#ff0000' }, { value: Number.NaN, color: '#000000' }, { value: 20, color: '#ffff00' }, { value: 80, color: '#00ff00' },
    ])).toEqual([{ value: 20, color: '#ffff00' }, { value: 80, color: '#00ff00' }]);
  });
});

describe('formatValue', () => {
  it('uses fewer decimals as the number grows, or the decimals asked for', () => {
    expect(formatValue(null)).toBe('—');
    expect(formatValue(3.14159)).toBe((3.14).toLocaleString());
    expect(formatValue(1234.5)).toBe((1235).toLocaleString());
    expect(formatValue(2, 1)).toBe((2).toLocaleString(undefined, { minimumFractionDigits: 1 }));
  });
});

describe('target rules', () => {
  const measured = { data_type: 'float32', category: 'NATIVE', profile_point_key: null };
  const enumPoint = { data_type: 'enum16', category: 'NATIVE', profile_point_key: null };
  const bitfield = { data_type: 'bitfield16', category: 'NATIVE', profile_point_key: null };
  const bool = { data_type: 'bool', category: 'NATIVE', profile_point_key: null };
  const computedOnRead = { data_type: 'float32', category: 'VIRTUAL', profile_point_key: null };
  const storedVirtual = { data_type: 'float32', category: 'VIRTUAL', profile_point_key: 'soc' };

  it('lists every point for series and points', () => {
    for (const candidate of [measured, enumPoint, computedOnRead]) {
      expect(pointFitsRule('series', candidate)).toBe(true);
      expect(pointFitsRule('point', candidate)).toBe(true);
    }
  });

  it('lists only stored measured values for a measured point', () => {
    expect(pointFitsRule('measured_point', measured)).toBe(true);
    expect(pointFitsRule('measured_point', storedVirtual)).toBe(true);
    expect(pointFitsRule('measured_point', computedOnRead)).toBe(false);
    expect(pointFitsRule('measured_point', enumPoint)).toBe(false);
    expect(pointFitsRule('measured_point', bitfield)).toBe(false);
  });

  it('lists only enums, bools and bitfields for a status point', () => {
    expect(pointFitsRule('status_point', enumPoint)).toBe(true);
    expect(pointFitsRule('status_point', bitfield)).toBe(true);
    expect(pointFitsRule('status_point', bool)).toBe(true);
    expect(pointFitsRule('status_point', measured)).toBe(false);
  });

  it('offers functions and forecasts only for series, bits except for measured points', () => {
    expect(ruleTakesSeries('series')).toBe(true);
    expect(ruleTakesSeries('status_point')).toBe(false);
    expect(ruleTakesBits('status_point')).toBe(true);
    expect(ruleTakesBits('measured_point')).toBe(false);
  });
});
