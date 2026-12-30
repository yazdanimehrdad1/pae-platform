import { describe, expect, it } from 'vitest';
import type { FormulationConstraint } from '@/api/types/optimizer';
import {
  clampSlot,
  formatResidual,
  horizonChartRows,
  objectiveWaterfall,
  slotAtTime,
  instancesAt,
  isFormulationState,
  parameterValue,
  replanStarts,
  slotRows,
} from '@/features/sizing/lib/formulation';

const constraint = (instances: FormulationConstraint['instances']): FormulationConstraint => ({
  name: 'Battery power', expression: 'charge[b,t] + discharge[b,t] ≤ power_kw[b]', scope: 'each battery and slot',
  description: '', instances,
});

describe('formulation', () => {
  it('starts each re-plan one re-plan interval after the previous', () => {
    expect(replanStarts('2025-07-07T05:00:00Z', 3, 60)).toEqual([
      Date.parse('2025-07-07T05:00:00Z'), Date.parse('2025-07-07T06:00:00Z'), Date.parse('2025-07-07T07:00:00Z'),
    ]);
  });

  it('shows the rows of the picked slot, every battery, and all rows of a once-only constraint', () => {
    const perSlot = constraint([
      { slot: 0, battery: 'a', text: 'charge[0,0] + discharge[0,0] ≤ 100' },
      { slot: 1, battery: 'a', text: 'charge[0,1] + discharge[0,1] ≤ 100' },
      { slot: 1, battery: 'b', text: 'charge[1,1] + discharge[1,1] ≤ 50' },
    ]);
    expect(instancesAt(perSlot, 1).map(row => row.battery)).toEqual(['a', 'b']);
    const once = constraint([{ slot: null, battery: null, text: 'peak[p0] ≥ 420' }]);
    expect(instancesAt(once, 7)).toHaveLength(1);
  });

  it('prints parameters with their unit, or that they are not set', () => {
    expect(parameterValue({ symbol: 'Δt', meaning: '', value: 0.25, unit: 'h' })).toBe('0.25 h');
    expect(parameterValue({ symbol: 'export_limit_kw', meaning: '', value: null, unit: 'kW' })).toBe('not set');
    expect(parameterValue({ symbol: 'η', meaning: '', value: 0.9380831519646859, unit: '' })).toBe('0.938083');
  });

  it('lists each slot with the demand periods it falls in', () => {
    const formulation = {
      series: {
        times: ['2025-07-07T05:00:00Z', '2025-07-07T05:15:00Z'], load_kw: [600, 620], pv_kw: [0, 5],
        import_price_per_kwh: [0.1, 0.1], export_price_per_kwh: [0, 0],
      },
      demand_periods: [
        { symbol: 'p0', charge: 'flat_demand', billing_month: '2025-07', rate_per_kw: 15, month_to_date_peak_kw: 0, slots: [0, 1] },
        { symbol: 'p1', charge: 'demand:1', billing_month: '2025-07', rate_per_kw: 8, month_to_date_peak_kw: 0, slots: [1] },
      ],
    };
    const rows = slotRows(formulation);
    expect(rows[1]).toMatchObject({ slot: 1, loadKw: 620, pvKw: 5, periods: ['p0', 'p1'] });
    expect(rows[0].periods).toEqual(['p0']);
  });

  it('keeps the slot inside the horizon and knows its router state', () => {
    expect(clampSlot(500, 192)).toBe(191);
    expect(clampSlot(-3, 192)).toBe(0);
    expect(clampSlot(Number.NaN, 192)).toBe(0);
    expect(isFormulationState({ request: { start: 'x', batteries: [] } })).toBe(true);
    expect(isFormulationState(null)).toBe(false);
    expect(isFormulationState({ request: 'x' })).toBe(false);
  });

  it('writes a solver residual in scientific form, 0 as 0 and a missing one as a dash', () => {
    expect(formatResidual(0)).toBe('0');
    expect(formatResidual(3.2e-9)).toBe('3.20e-9');
    expect(formatResidual(null)).toBe('—');
  });

  // A run of 10 days, hourly for brevity, and a re-plan of 4 h starting on day 5.
  const HOUR = 3_600_000;
  const RUN_START = Date.parse('2026-06-01T00:00:00Z');
  const runTimes = Array.from({ length: 240 }, (_, hour) => new Date(RUN_START + hour * HOUR).toISOString());
  const horizonTimes = runTimes.slice(120, 124);
  const lp = {
    slot_hours: 1,
    run_series: {
      times: runTimes,
      load_kw: runTimes.map((_, hour) => hour),
      pv_kw: runTimes.map(() => 0),
      import_price_per_kwh: runTimes.map(() => 0.2),
      export_price_per_kwh: runTimes.map(() => 0.05),
    },
    series: {
      times: horizonTimes,
      load_kw: [1, 2, 3, 4],
      pv_kw: [0, 0, 0, 0],
      import_price_per_kwh: [0.2, 0.2, 0.2, 0.2],
      export_price_per_kwh: [0.05, 0.05, 0.05, 0.05],
    },
  };

  it('shows the re-plan, a week around it or the whole run, with the forecast only on its horizon', () => {
    const replan = horizonChartRows(lp, 'replan');
    expect(replan.map(row => row.load)).toEqual([120, 121, 122, 123]);
    expect(replan.map(row => row.forecastLoad)).toEqual([1, 2, 3, 4]);

    const week = horizonChartRows(lp, 'week');
    expect(week).toHaveLength(7 * 24);
    // Three days before the re-plan (day 5 minus 3 = day 2).
    expect(week[0].time).toBe(RUN_START + 48 * HOUR);
    expect(week.filter(row => row.forecastLoad !== null)).toHaveLength(4);

    expect(horizonChartRows(lp, 'run')).toHaveLength(240);
  });

  it('keeps the week inside the run near its end', () => {
    const late = { ...lp, series: { ...lp.series, times: runTimes.slice(230, 234) } };
    const week = horizonChartRows(late, 'week');
    expect(week).toHaveLength(7 * 24);
    expect(week[week.length - 1].time).toBe(RUN_START + 239 * HOUR);
  });

  it('maps a chart time to the horizon slot, and nothing outside it', () => {
    expect(slotAtTime(lp, RUN_START + 122 * HOUR + 10)).toBe(2);
    expect(slotAtTime(lp, RUN_START + 124 * HOUR)).toBeNull();
    expect(slotAtTime(lp, RUN_START)).toBeNull();
  });

  it('runs the objective terms as a waterfall to the total, skipping terms without a value', () => {
    expect(objectiveWaterfall([
      { name: 'Energy', value: 100 },
      { name: 'Demand charges', value: 40 },
      { name: 'Unknown', value: null },
      { name: 'Energy left at the end', value: -30 },
    ])).toEqual([
      { name: 'Energy', value: 100, from: 0, to: 100 },
      { name: 'Demand charges', value: 40, from: 100, to: 140 },
      { name: 'Energy left at the end', value: -30, from: 140, to: 110 },
    ]);
  });
});
