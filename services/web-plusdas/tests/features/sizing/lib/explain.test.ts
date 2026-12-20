import { describe, expect, it } from 'vitest';
import type { SizingShortfall } from '@/api/types/optimizer';
import { formatDay, formatMoment, procedureSteps, sizeWhy } from '@/features/sizing/lib/explain';
import { candidate, outcome, result } from '../fixtures';

// 450 kW import limit; without a battery 150 kW over for 2 h (300 kWh) a day, on 14 days.
const limits = { import_limit_kw: 450, export_limit_kw: null, allowed_pv_curtailment_pct: 0 };
const shortfall = (fields: Partial<SizingShortfall>): SizingShortfall => ({
  hours_power: 0, hours_energy: 0, worst_time: '2026-07-31T17:00:00Z', worst_kw: 50,
  worst_cause: 'power', worst_day: '2026-07-31', worst_day_kwh: 100, ...fields,
});
const meets = (holdKwh: number) => ({
  meets_limits: true, import_shortfall: null, curtailment_shortfall: null,
  hold_peak_kw: 150, hold_day: '2026-07-31', hold_day_kwh: holdKwh, deliverable_kwh: 478,
  store_peak_kw: null, store_day: null, store_day_kwh: null, storable_kwh: 540,
});
const scenario = result({
  limits,
  timezone: 'America/Chicago',
  need: {
    import_over_kw: 150, import_over_days: 14, import_worst_day: '2026-07-31', import_worst_day_kwh: 300,
    pv_over_kw: null, pv_over_days: null, pv_worst_day: null, pv_worst_day_kwh: null, power_kw: 150, energy_kwh: 376,
  },
  candidate_basis: { source: 'limits', power_factors: [0.5, 1], energy_factors: [1, 1.5], peak_fractions: [], durations_h: [] },
  candidates: [
    candidate({ power_kw: 100, energy_kwh: 600, outcome: outcome({ meets_limits: false }), verdict: {
      ...meets(40), meets_limits: false, import_shortfall: shortfall({ hours_power: 730.5 }),
    } }),
    candidate({ power_kw: 150, energy_kwh: 350, outcome: outcome({ meets_limits: false }), verdict: {
      ...meets(10), meets_limits: false, import_shortfall: shortfall({ worst_cause: 'energy', hours_energy: 91, worst_day_kwh: 22 }),
    } }),
    candidate({ power_kw: 150, energy_kwh: 600, outcome: outcome({ meets_limits: true }), verdict: meets(15) }),
    candidate({ power_kw: 200, energy_kwh: 1200, outcome: outcome({ meets_limits: true }), verdict: meets(60) }),
  ],
  recommended_index: 2,
  recommended_by: 'size',
  featured_index: 2,
});

describe('explain', () => {
  it('formats days and moments in the study zone', () => {
    expect(formatDay('2026-07-31')).toBe('Jul 31');
    expect(formatMoment('2026-07-31T17:00:00Z', 'America/Chicago')).toBe('Jul 31, 12:00');
  });

  it('walks through the run in four steps with its own numbers', () => {
    const steps = procedureSteps(scenario);
    expect(steps.map(step => step.title)).toEqual(['The year without a battery', 'The sizes tried', 'Each size, simulated', 'The choice']);
    expect(steps[0].lines[1]).toBe('Without a battery, import goes over the 450 kW limit on 14 days, by up to 150 kW. The worst day, Jul 31, is 300 kWh over.');
    expect(steps[1].lines[1]).toContain('Tried 0.5×, 1× that power with 1×, 1.5× that energy: 4 sizes');
    expect(steps[2].lines[1]).toContain('Import above 450 kW is discharged away');
    expect(steps[3].lines).toEqual([
      '2 of 4 sizes keep within the limits all year.',
      'Recommended: 150 kW / 600 kWh, the smallest of them (least energy, then least power).',
    ]);
  });

  it('says a size lacks power, with the numbers', () => {
    expect(sizeWhy(scenario, 0)).toEqual({
      verdict: 'fails',
      lines: [
        'Power too small: at Jul 31, 12:00 the site needs 150 kW above the limit, the battery gives at most 100 kW.',
        'Over the import limit: 731 h a year at full power.',
      ],
    });
  });

  it('says a size lacks energy', () => {
    const why = sizeWhy(scenario, 1);
    expect(why.verdict).toBe('fails');
    expect(why.lines[0]).toBe('Energy too small: it runs empty on Jul 31 with 22 kWh still over the limit.');
    expect(why.lines[1]).toBe('Over the import limit: 91 h a year empty.');
  });

  it('marks the recommended size and how much a bigger one has to spare', () => {
    expect(sizeWhy(scenario, 2).lines).toEqual([
      'Holds the limits all year.',
      'Import peaks: on the hardest day (Jul 31) it delivers 15 kWh of the 478 kWh it can, at up to 150 kW of its 150 kW.',
      'Recommended: the smallest size that meets the limits.',
    ]);
    expect(sizeWhy(scenario, 3).lines[2]).toBe('Also meets them, larger than needed (power +33%, energy +100%).');
  });

  it('states wasted PV in kWh, so a few hours a year never read as 0%', () => {
    const exportLimits = { import_limit_kw: null, export_limit_kw: 50, allowed_pv_curtailment_pct: 0 };
    const why = sizeWhy(result({
      limits: exportLimits,
      candidates: [candidate({
        power_kw: 200, energy_kwh: 1200,
        outcome: outcome({ meets_limits: false, pv_curtailed_kwh: 31.6, pv_curtailed_pct: 0.004 }),
        verdict: { ...meets(0), hold_peak_kw: null, hold_day: null, hold_day_kwh: null, meets_limits: false,
          curtailment_shortfall: shortfall({ hours_power: 2, worst_day: '2026-09-07', worst_day_kwh: 12 }) },
      })],
    }), 0);
    expect(why.lines).toEqual([
      'Power too small for the PV: wastes 31.6 kWh of PV a year (under 0.1%, allowed 0%).',
      'Over the export limit: 2 h a year it already charges at full power. Worst day Sep 7, 12 kWh wasted.',
    ]);
  });

  it('names both causes when the battery was both at full power and full', () => {
    const exportLimits = { import_limit_kw: null, export_limit_kw: 50, allowed_pv_curtailment_pct: 0 };
    const both = shortfall({ worst_cause: 'energy', hours_power: 219, hours_energy: 64 });
    const why = sizeWhy(result({
      limits: exportLimits,
      candidates: [candidate({
        outcome: outcome({ meets_limits: false, pv_curtailed_kwh: 13242, pv_curtailed_pct: 1.7 }),
        verdict: { ...meets(0), meets_limits: false, curtailment_shortfall: both },
      })],
    }), 0);
    expect(why.lines[0]).toMatch(/^Power and energy too small for the PV/);
  });

  it('says what a passing size stores of the PV over the export limit', () => {
    const why = sizeWhy(result({
      limits: { import_limit_kw: null, export_limit_kw: 50, allowed_pv_curtailment_pct: 0 },
      candidates: [candidate({ power_kw: 310, outcome: outcome({ meets_limits: true }), verdict: {
        ...meets(0), hold_peak_kw: null, hold_day: null, hold_day_kwh: null,
        store_peak_kw: 204, store_day: '2026-09-07', store_day_kwh: 1045, storable_kwh: 1086,
      } })],
    }), 0);
    expect(why.lines).toEqual([
      'Holds the limits all year.',
      'PV over the export limit: on the hardest day (Sep 7) it stores 1,045 kWh of the 1,086 kWh it can take, at up to 204 kW of its 310 kW.',
    ]);
  });

  it('has no verdict without limits', () => {
    expect(sizeWhy(result(), 0)).toEqual({ verdict: 'none', lines: [] });
    expect(procedureSteps(result())[0].lines[1]).toContain('No grid limits were given');
  });
});
