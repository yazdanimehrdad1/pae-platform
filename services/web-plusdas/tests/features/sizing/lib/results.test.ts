import { describe, expect, it } from 'vitest';
import type { SizingCandidateResult, SizingResult, SizingSiteOutcome } from '@/api/types/optimizer';
import { featuredTitle, formatAmount, formatKw, resultColumns } from '@/features/sizing/lib/results';

const outcome = (fields: Partial<SizingSiteOutcome> = {}): SizingSiteOutcome => ({
  peak_import_kw: 500, grid_import_kwh: 1, grid_export_kwh: 0, import_over_limit_kwh: null,
  import_over_limit_hours: null, worst_import_day: null, pv_kwh: null, pv_curtailed_kwh: null,
  pv_curtailed_pct: null, self_consumption_pct: null, meets_limits: null, ...fields,
});
const candidate = (fields: Partial<SizingCandidateResult> = {}): SizingCandidateResult => ({
  power_kw: 100, energy_kwh: 200, outcome: outcome(), cycles_per_year: 100, average_peak_reduction_kw: 50,
  capex: null, annual_bill_after: null, annual_demand_savings: null, annual_energy_cost_change: null,
  annual_om_cost: null, first_year_net_savings: null, npv: null, simple_payback_years: null, ...fields,
});
const result = (fields: Partial<SizingResult> = {}): SizingResult => ({
  ran_at: '2026-12-19T00:00:00Z', timezone: 'UTC', limits: null, tariff: null, annual_bill_before: null,
  annual_fixed_charges: null,
  data_quality: { start: '', end: '', days: 365, slots: 1, missing_slots: 0, missing_pct: 0, peak_kw: 1, mean_kw: 1, import_kwh: 1, pv_missing_pct: null, warnings: [] },
  baseline: outcome(), candidates_suggested: true, candidates: [candidate()], recommended_index: null,
  best_npv_index: null, featured_index: 0, featured_months: [], featured_day: null, notes: [], ...fields,
});

describe('results', () => {
  it('shows a dash for what the study had no inputs for', () => {
    expect(formatAmount(null)).toBe('—');
    expect(formatKw(undefined)).toBe('—');
  });

  it('titles the featured size by why it was picked', () => {
    const limits = { import_limit_kw: 400, export_limit_kw: null, allowed_pv_curtailment_pct: 0 };
    expect(featuredTitle(result({ limits, recommended_index: 0 }))).toBe('Smallest size that meets the limits');
    expect(featuredTitle(result({ limits }))).toContain('No size tried meets the limits');
    expect(featuredTitle(result({ best_npv_index: 0 }))).toBe('Best value (highest NPV)');
    expect(featuredTitle(result())).toBe('Largest peak reduction');
  });

  it('shows money and PV columns only when the result has them', () => {
    expect(resultColumns(result())).toEqual({ importLimit: false, limits: false, pv: false, capex: false, bill: false, npv: false });
    const withMoney = result({ annual_bill_before: 10, candidates: [candidate({ capex: 5, npv: 1 })], baseline: outcome({ pv_kwh: 9 }) });
    expect(resultColumns(withMoney)).toMatchObject({ pv: true, capex: true, bill: true, npv: true });
  });
});
