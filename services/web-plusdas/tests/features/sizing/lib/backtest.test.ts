import { describe, expect, it } from 'vitest';
import type { BacktestResponse, BacktestRun, SizingStudyInputs } from '@/api/types/optimizer';
import {
  backtestChartRows,
  backtestRequest,
  captureSummary,
  defaultBacktestDraft,
  firstBacktestDate,
  lastBacktestDate,
  replayedDays,
  studyGaps,
  type BacktestDraft,
} from '@/features/sizing/lib/backtest';
import { candidate } from '../fixtures';

const inputs: SizingStudyInputs = {
  load: { kind: 'typical', load_type: 'office', min_kw: 50, max_kw: 200, year: 2025 },
  tariff: { tariff_id: 3, version: 2 },
  grid: { import_limit_kw: 150, export_limit_kw: null, allowed_pv_curtailment_pct: 0 },
  battery: {
    round_trip_efficiency_pct: 90, min_soc_pct: 5, max_soc_pct: 95, fixed_cost: 0,
    annual_om_pct_of_capex: 1.5, annual_capacity_fade_pct: 2,
  },
} as SizingStudyInputs;

const draft = (fields: Partial<BacktestDraft> = {}): BacktestDraft => ({
  candidateIndex: 0, powerKw: '100', energyKwh: '200', startDate: '2025-06-02', days: '7', resolveMinutes: 60, ...fields,
});

const run = (name: BacktestRun['name'], grid: number[], soc: number[]): BacktestRun => ({
  name, label: name, bill_total: 0, bill_savings: 0, solve_count: 1, import_kwh: 0, export_kwh: 0, peak_import_kw: 0,
  pv_curtailed_kwh: 0, discharged_kwh: 0, import_over_limit_kwh: 0, grid_kw: grid, battery_kw: grid.map(() => 0), soc_pct: soc,
  cost: { import_energy: 0, export_revenue: 0, demand_charge_increase: 0, degradation: 0, terminal_energy_credit: 0, objective: 0 },
});

const response = (fields: Partial<BacktestResponse> = {}): BacktestResponse => ({
  start: '2025-06-02T00:00:00Z', slot_minutes: 15, slot_count: 2, timezone: 'UTC', tariff: { tariff_id: 3, version: 2 },
  tariff_name: 'Flat', load_kw: [100, 120], pv_kw: [0, 10],
  runs: [run('no_battery', [100, 110], [0, 0]), run('lp_persistence', [80, 90], [50, 40])],
  capture_pct: 92.5, forecast_loss: 3, control_loss: 1, notes: [], ...fields,
});

describe('backtest', () => {
  it('starts the day after the data begins (the forecast needs one day), local midnight', () => {
    expect(firstBacktestDate('2025-01-01T00:00:00Z', 'UTC')).toBe('2025-01-02');
    // 2025-01-01T08:00Z is midnight in Los Angeles: that day is the warm-up.
    expect(firstBacktestDate('2025-01-01T08:00:00Z', 'America/Los_Angeles')).toBe('2025-01-02');
    // Data from mid-morning: the first full local day is the warm-up.
    expect(firstBacktestDate('2025-01-01T10:30:00Z', 'UTC')).toBe('2025-01-03');
  });

  it('defaults to the featured size and at most a week inside the data', () => {
    const sizes = [candidate(), candidate({ power_kw: 250, energy_kwh: 500 })];
    const span = { start: '2025-01-01T00:00:00Z', end: '2025-01-05T00:00:00Z', timezone: 'UTC' };
    expect(defaultBacktestDraft(sizes, 1, span)).toMatchObject({ candidateIndex: 1, powerKw: '250', energyKwh: '500', startDate: '2025-01-02', days: '3' });
    // Typed-in inputs have no sizes yet: the user enters one.
    expect(defaultBacktestDraft([], null, span)).toMatchObject({ candidateIndex: 'custom', powerKw: '', energyKwh: '' });
  });

  it('builds the request from the saved study and the size', () => {
    const { request, errors } = backtestRequest(inputs, 'UTC', draft());
    expect(errors).toEqual([]);
    expect(request).toMatchObject({
      tariff: { tariff_id: 3, version: 2 }, start: '2025-06-02T00:00:00.000Z', days: 7, resolve_every_minutes: 60,
      limits: { import_limit_kw: 150, export_limit_kw: null },
      batteries: [{ power_kw: 100, energy_kwh: 200, round_trip_efficiency_pct: 90, min_soc_pct: 5, max_soc_pct: 95 }],
    });
  });

  it('says what is missing', () => {
    const { request, errors } = backtestRequest({ ...inputs, tariff: null }, 'UTC', draft({ powerKw: '', days: '40' }));
    expect(request).toBeNull();
    expect(errors.join(' ')).toMatch(/tariff/);
    expect(errors.join(' ')).toMatch(/power/);
    expect(errors.join(' ')).toMatch(/1 to 31 days/);
  });

  it('keeps the replay inside the data: the last full local day, and refuses days outside it', () => {
    expect(lastBacktestDate('2026-01-01T06:00:00Z', 'America/Chicago')).toBe('2025-12-31');
    const dateRange = { first: '2025-01-02', last: '2025-12-31' };
    expect(backtestRequest(inputs, 'UTC', draft({ startDate: '2025-12-25', days: '7' }), dateRange).errors).toEqual([]);
    const late = backtestRequest(inputs, 'UTC', draft({ startDate: '2025-12-26', days: '7' }), dateRange);
    expect(late.request).toBeNull();
    expect(late.errors.join(' ')).toMatch(/2025-01-02 to 2025-12-31/);
    expect(backtestRequest(inputs, 'UTC', draft({ startDate: '2025-01-01', days: '1' }), dateRange).request).toBeNull();
  });

  it('names what a study lacks for the optimization', () => {
    expect(studyGaps(inputs)).toEqual([]);
    expect(studyGaps({ ...inputs, load: null, tariff: null } as SizingStudyInputs)).toEqual([
      'a load profile', 'a tariff (the optimization bills against it)',
    ]);
  });

  it('charts the grid without a battery against the optimizer', () => {
    expect(backtestChartRows(response())).toEqual([
      { time: Date.parse('2025-06-02T00:00:00Z'), load: 100, pv: 0, withoutBattery: 100, optimizer: 80, soc: 50 },
      { time: Date.parse('2025-06-02T00:15:00Z'), load: 120, pv: 10, withoutBattery: 110, optimizer: 90, soc: 40 },
    ]);
    expect(replayedDays(response({ slot_count: 96 * 7 }))).toBe(7);
    expect(captureSummary(response())).toContain('92.5%');
    expect(captureSummary(response({ capture_pct: null }))).toMatch(/No battery plan/);
  });
});
