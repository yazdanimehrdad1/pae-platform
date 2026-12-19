import { describe, expect, it } from 'vitest';
import type { SizingStudy } from '@/api/types/optimizer';
import { emptyDraft, parseProfileCsv, toDraft, toInputs } from '@/features/sizing/lib/draft';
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
  it('leaves out what is not entered yet, so the checklist lists it', () => {
    const { inputs, errors } = toInputs(emptyDraft());
    expect(errors).toEqual([]);
    expect(inputs.load).toBeUndefined();
    expect(inputs.tariff).toBeUndefined();
    expect(inputs.battery).toBeUndefined();
    expect(inputs.finance).toEqual({ lifetime_years: 15, discount_rate_pct: 8 });
    expect(inputs.candidates).toEqual({ power_kw: [], energy_kwh: [] });
  });

  it('builds a historian source with signed points and the entered prices', () => {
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
      demandCharge: '15',
      energyPrice: '0.12',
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
    expect(inputs.tariff).toEqual({ demand_charge_per_kw_month: 15, energy_price_per_kwh: 0.12, export_price_per_kwh: 0 });
    expect(inputs.battery?.energy_cost_per_kwh).toBe(250);
    expect(inputs.candidates).toEqual({ power_kw: [100, 200], energy_kwh: [200, 400] });
  });

  it('refuses sizes given only for power, and numbers that are not numbers', () => {
    const { errors } = toInputs({ ...emptyDraft(), powersKw: '100', demandCharge: 'abc' });
    expect(errors).toHaveLength(2);
  });

  it('round-trips a stored study through the form', () => {
    const draft = { ...emptyDraft(), name: 'CSV', loadKind: 'manual' as const, manualCsv: 'time,kw\n2026-01-01T00:00:00.000Z,10\n2026-01-01T00:15:00.000Z,11' };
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
      { date: '2026-07-01', times: ['2026-07-01T07:00:00Z'], original_kw: [600.04], shaved_kw: [450], battery_kw: [150], soc_pct: [55.4] },
      'America/Los_Angeles',
    );
    expect(rows).toEqual([{ time: '00:00', original: 600, shaved: 450, soc: 55 }]);
  });
});
