import { describe, expect, it } from 'vitest';
import type { SizingStudy } from '@/api/types/optimizer';
import { emptyDraft, parseProfileCsv, previewRequest, timezoneDefault, toDraft, toInputs } from '@/features/sizing/lib/draft';
import { peakDayRows } from '@/features/sizing/lib/results';
import { isPowerUnit } from '@/features/sizing/lib/units';

describe('parseProfileCsv', () => {
  it('reads time,kW lines, skips a header and reads times without an offset as UTC', () => {
    const { samples, errors } = parseProfileCsv('time,kw\n2026-01-01T00:00:00Z,10\n2026-01-01 00:15,12.5\n');
    expect(errors).toEqual([]);
    expect(samples).toEqual([
      { time: '2026-01-01T00:00:00.000Z', kw: 10 },
      { time: '2026-01-01T00:15:00.000Z', kw: 12.5 },
    ]);
  });

  it('reports lines it cannot read', () => {
    const { samples, errors } = parseProfileCsv('2026-01-01T00:00:00Z,10\nnot a line\n');
    expect(samples).toHaveLength(1);
    expect(errors[0]).toContain('Line 2');
  });
});

describe('toInputs', () => {
  it('leaves out what is not entered yet; battery performance starts at defaults, costs empty', () => {
    const { inputs, errors } = toInputs(emptyDraft());
    expect(errors).toEqual([]);
    expect(inputs.load).toBeUndefined();
    expect(inputs.pv).toBeUndefined();
    expect(inputs.grid).toBeUndefined();
    expect(inputs.tariff).toBeUndefined();
    expect(inputs.battery?.energy_cost_per_kwh).toBeNull();
    expect(inputs.battery?.round_trip_efficiency_pct).toBe(88);
    expect(inputs.finance).toEqual({ lifetime_years: 15, discount_rate_pct: 8 });
    expect(inputs.candidates).toEqual({ power_kw: [], energy_kwh: [] });
  });

  it('builds a historian source with signed points, the picked tariff version and the entered prices', () => {
    const draft = {
      ...emptyDraft(),
      loadKind: 'historian' as const,
      siteId: '7',
      components: [
        { deviceId: '1', pointId: '11', label: 'Meter', sign: 1 as const },
        { deviceId: '2', pointId: '12', label: 'PV', sign: -1 as const },
      ],
      startDate: '2026-01-01',
      endDate: '2027-01-01',
      tariffId: 3,
      tariffVersion: 2,
      energyCost: '250',
      powerCost: '150',
      powersKw: '100, 200',
      energiesKwh: '200,400',
    };
    const { inputs, errors } = toInputs(draft);
    expect(errors).toEqual([]);
    expect(inputs.load).toEqual({
      kind: 'historian',
      site_id: 7,
      components: [
        { device_id: 1, point_id: 11, label: 'Meter', sign: 1 },
        { device_id: 2, point_id: 12, label: 'PV', sign: -1 },
      ],
      start: '2026-01-01T00:00:00Z',
      end: '2027-01-01T00:00:00Z',
    });
    expect(inputs.tariff).toEqual({ tariff_id: 3, version: 2 });
    expect(inputs.battery?.energy_cost_per_kwh).toBe(250);
    expect(inputs.candidates).toEqual({ power_kw: [100, 200], energy_kwh: [200, 400] });
  });

  it('refuses sizes given only for power, and numbers that are not numbers', () => {
    const { errors } = toInputs({ ...emptyDraft(), powersKw: '100', energyCost: 'abc' });
    expect(errors).toHaveLength(2);
  });

  it('builds grid limits only when one is entered, and refuses a zero import limit', () => {
    expect(toInputs({ ...emptyDraft(), exportLimitKw: '0' }).inputs.grid).toEqual({
      import_limit_kw: null, export_limit_kw: 0, allowed_pv_curtailment_pct: 0,
    });
    expect(toInputs({ ...emptyDraft(), importLimitKw: '0' }).errors).toHaveLength(1);
  });

  it('builds a PV source from historian points and round-trips it with the limits', () => {
    const draft = {
      ...emptyDraft(),
      pvKind: 'historian' as const,
      pvSiteId: '7',
      pvComponents: [{ deviceId: '3', pointId: '30', label: 'Inverter', sign: 1 as const }],
      pvStartDate: '2025-01-01',
      pvEndDate: '2026-01-01',
      importLimitKw: '500',
      exportLimitKw: '100',
      allowedCurtailmentPct: '2',
    };
    const { inputs, errors } = toInputs(draft);
    expect(errors).toEqual([]);
    expect(inputs.pv).toEqual({
      kind: 'historian', site_id: 7,
      components: [{ device_id: 3, point_id: 30, label: 'Inverter', sign: 1 }],
      start: '2025-01-01T00:00:00Z', end: '2026-01-01T00:00:00Z',
    });
    const study: SizingStudy = {
      id: 3, name: 'PV', site_id: null, inputs, result: null,
      created_at: '2026-12-19T00:00:00Z', updated_at: '2026-12-19T00:00:00Z',
    };
    expect(toInputs(toDraft(study)).inputs).toEqual(inputs);
  });

  it('builds a typical profile source and refuses max below min', () => {
    const draft = { ...emptyDraft(), loadKind: 'typical' as const, typicalType: 'school' as const, typicalMinKw: '20', typicalMaxKw: '250', typicalYear: '2025' };
    expect(toInputs(draft).inputs.load).toEqual({ kind: 'typical', load_type: 'school', min_kw: 20, max_kw: 250, year: 2025 });
    const { inputs, errors } = toInputs({ ...draft, typicalMaxKw: '10' });
    expect(inputs.load).toBeUndefined();
    expect(errors).toHaveLength(1);
  });

  it('round-trips a typical profile through the form', () => {
    const draft = { ...emptyDraft(), loadKind: 'typical' as const, typicalType: 'office' as const, typicalMinKw: '50', typicalMaxKw: '300', typicalYear: '2024' };
    const { inputs } = toInputs(draft);
    const study: SizingStudy = {
      id: 2, name: 'Typical', site_id: null, inputs, result: null,
      created_at: '2026-12-19T00:00:00Z', updated_at: '2026-12-19T00:00:00Z',
    };
    expect(toInputs(toDraft(study)).inputs).toEqual(inputs);
  });

  it('builds a typical PV source with optional tilt and azimuth, and round-trips it', () => {
    const draft = { ...emptyDraft(), pvKind: 'typical' as const, pvTypicalKwp: '300', pvLatitude: '37.42', pvLongitude: '-122.08', pvClimate: 'sunny' as const };
    const { inputs, errors } = toInputs(draft);
    expect(errors).toEqual([]);
    expect(inputs.pv).toEqual({ kind: 'typical', capacity_kwp: 300, latitude: 37.42, longitude: -122.08, climate: 'sunny', tilt_deg: null, azimuth_deg: null });
    const study: SizingStudy = {
      id: 3, name: 'PV', site_id: null, inputs, result: null,
      created_at: '2026-12-19T00:00:00Z', updated_at: '2026-12-19T00:00:00Z',
    };
    expect(toInputs(toDraft(study)).inputs).toEqual(inputs);
  });

  it('fills an empty time zone with the browser zone, never an entered one', () => {
    expect(timezoneDefault(emptyDraft(), 'America/Denver')).toEqual({ timezone: 'America/Denver' });
    expect(timezoneDefault({ ...emptyDraft(), timezone: 'Europe/Paris' }, 'America/Denver')).toEqual({});
  });

  it('previews only a complete load, with the PV and zone as entered', () => {
    expect(previewRequest(emptyDraft())).toBeNull();
    const draft = {
      ...emptyDraft(), timezone: 'America/Chicago', loadKind: 'typical' as const, typicalType: 'office' as const,
      typicalMinKw: '50', typicalMaxKw: '300', typicalYear: '2025',
      pvKind: 'typical' as const, pvTypicalKwp: '200', pvLatitude: '41.9', pvLongitude: '-87.6',
    };
    expect(previewRequest(draft)).toEqual({
      timezone: 'America/Chicago',
      load: { kind: 'typical', load_type: 'office', min_kw: 50, max_kw: 300, year: 2025 },
      pv: { kind: 'typical', capacity_kwp: 200, latitude: 41.9, longitude: -87.6, climate: 'average', tilt_deg: null, azimuth_deg: null },
    });
  });

  it('refuses a typical PV source off the map', () => {
    const draft = { ...emptyDraft(), pvKind: 'typical' as const, pvTypicalKwp: '100', pvLatitude: '95', pvLongitude: '0', pvTiltDeg: '120' };
    const { inputs, errors } = toInputs(draft);
    expect(inputs.pv).toBeUndefined();
    expect(errors).toEqual(['PV: the latitude must be between -90 and 90.', 'PV: the tilt must be 0 to 90 degrees.']);
  });

  it('round-trips a stored study through the form', () => {
    const draft = { ...emptyDraft(), name: 'CSV', tariffId: 1, tariffVersion: 4, loadKind: 'manual' as const, manualCsv: 'time,kw\n2026-01-01T00:00:00.000Z,10\n2026-01-01T00:15:00.000Z,11' };
    const { inputs } = toInputs(draft);
    const study: SizingStudy = {
      id: 1, name: 'CSV', site_id: null, inputs, result: null,
      created_at: '2026-12-19T00:00:00Z', updated_at: '2026-12-19T00:00:00Z',
    };
    expect(toInputs(toDraft(study)).inputs).toEqual(inputs);
  });
});

describe('helpers', () => {
  it('accepts only power units', () => {
    expect(isPowerUnit(' kW ')).toBe(true);
    expect(isPowerUnit('kWh')).toBe(false);
    expect(isPowerUnit(null)).toBe(false);
  });

  it('shows the peak day in the billing time zone', () => {
    const rows = peakDayRows(
      { date: '2026-07-01', reason: '', pv_kw: null, times: ['2026-07-01T07:00:00Z'], original_kw: [600.04], shaved_kw: [450], battery_kw: [150], soc_pct: [55.4] },
      'America/Los_Angeles',
    );
    expect(rows).toEqual([{ time: '00:00', original: 600, shaved: 450, soc: 55 }]);
  });
});
