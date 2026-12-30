import { describe, expect, it } from 'vitest';
import type { UtilityRateStatus, UtilityRateSummary } from '@/api/types/utilityRates';
import { describeTariff, flatTariffBody, groupByUtility, periodsUsed, rateStatusText, tierRows } from '@/features/sizing/lib/tariffs';

const status = (fields: Partial<UtilityRateStatus>): UtilityRateStatus => ({
  label: 'abc12345', checked_at: '2026-12-19T00:00:00Z', found: true, ended: false, ...fields,
});
const rate = (utility: string, name: string): UtilityRateSummary => ({ label: `${utility}${name}`, utility, name });

describe('flatTariffBody', () => {
  it('bills one energy price every hour and one demand charge on the month peak', () => {
    const body = flatTariffBody({ utility: ' City ', demandPerKwMonth: 15, energyPerKwh: 0.12, exportPerKwh: 0.03 });
    expect(body.utility).toBe('City');
    expect(body.energy?.periods).toEqual([[{ rate: 0.12, adjustment: 0 }]]);
    expect(body.energy?.schedule.weekday).toHaveLength(12);
    expect(body.energy?.schedule.weekend[0]).toHaveLength(24);
    expect(body.flat_demand?.months).toEqual(Array(12).fill(0));
    expect(body.export_price_per_kwh).toBe(0.03);
    expect(body.demand).toBeUndefined();
  });
});

describe('describeTariff', () => {
  it('lists price ranges, the fixed charge and what the bill leaves out', () => {
    const body = {
      ...flatTariffBody({ utility: '', demandPerKwMonth: 10, energyPerKwh: 0.1, exportPerKwh: 0 }),
      energy: {
        periods: [[{ rate: 0.1, adjustment: 0.02 }], [{ rate: 0.3, adjustment: 0 }]],
        schedule: { weekday: [], weekend: [] },
      },
      fixed_charge: { amount: 20, per: 'month' as const },
      unsupported: ['coincidentratestructure'],
    };
    const lines = describeTariff(body);
    expect(lines[0]).toContain('0.12–0.3 per kWh (2 time-of-use periods)');
    expect(lines.some(line => line.includes("month's peak: 10 per kW"))).toBe(true);
    expect(lines).toContain('Fixed charge: 20 per month');
    expect(lines.at(-1)).toContain('coincidentratestructure');
  });

  it('warns when there is no demand charge', () => {
    const body = { ...flatTariffBody({ utility: '', demandPerKwMonth: 0, energyPerKwh: 0.1, exportPerKwh: 0 }), flat_demand: null };
    expect(describeTariff(body).at(-1)).toContain('No demand charge');
  });
});

describe('rateStatusText', () => {
  it('names the replacement first, then the end date, else current', () => {
    expect(rateStatusText(status({ found: false })).tone).toBe('error');
    expect(rateStatusText(status({ ended: true, superseded_by: [rate('PG&E', 'B-19 new')] })).text).toBe('Replaced by B-19 new');
    expect(rateStatusText(status({ ended: true, end_date: '2026-03-26T00:00:00Z' }))).toEqual({ text: 'Ended 2026-03-26', tone: 'warning' });
    expect(rateStatusText(status({}))).toEqual({ text: 'Current', tone: 'ok' });
  });
});

describe('groupByUtility', () => {
  it('groups and sorts by utility then rate name, filtering on either', () => {
    const items = [rate('PG&E', 'B-19'), rate('City', 'Z'), rate('PG&E', 'A-10')];
    expect(groupByUtility(items).map(([utility, rates]) => [utility, rates.map(item => item.name)])).toEqual([
      ['City', ['Z']],
      ['PG&E', ['A-10', 'B-19']],
    ]);
    expect(groupByUtility(items, 'b-19')).toEqual([['PG&E', [items[0]]]]);
  });
});

describe('tierRows and periodsUsed', () => {
  it('lists each period and tier with its price and limit', () => {
    const rows = tierRows([
      [{ rate: 0.1, adjustment: 0.01, max_units: 500, unit: 'kWh' }, { rate: 0.2, adjustment: 0 }],
      [{ rate: 0.3, adjustment: 0, sell: 0.05 }],
    ]);
    expect(rows).toEqual([
      { period: 0, tier: 1, price: 0.11, upTo: 500, unit: 'kWh', sell: null },
      { period: 0, tier: 2, price: 0.2, upTo: null, unit: null, sell: null },
      { period: 1, tier: 1, price: 0.3, upTo: null, unit: null, sell: 0.05 },
    ]);
  });

  it('finds the periods a schedule uses', () => {
    expect(periodsUsed({ weekday: [[2, 0, 2]], weekend: [[1]] })).toEqual([0, 1, 2]);
  });
});
