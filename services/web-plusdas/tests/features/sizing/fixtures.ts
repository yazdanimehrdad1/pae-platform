// Builders for sizing results in tests: every field filled, override what a test is about.
import type { SizingCandidateResult, SizingResult, SizingSiteOutcome } from '@/api/types/optimizer';

export const outcome = (fields: Partial<SizingSiteOutcome> = {}): SizingSiteOutcome => ({
  peak_import_kw: 500, grid_import_kwh: 1, grid_export_kwh: 0, import_over_limit_kwh: null,
  import_over_limit_hours: null, worst_import_day: null, pv_kwh: null, pv_curtailed_kwh: null,
  pv_curtailed_pct: null, self_consumption_pct: null, meets_limits: null, ...fields,
});

export const candidate = (fields: Partial<SizingCandidateResult> = {}): SizingCandidateResult => ({
  power_kw: 100, energy_kwh: 200, outcome: outcome(), verdict: null, cycles_per_year: 100, average_peak_reduction_kw: 50,
  capex: null, annual_bill_after: null, annual_demand_savings: null, annual_energy_cost_change: null,
  annual_om_cost: null, first_year_net_savings: null, npv: null, simple_payback_years: null, ...fields,
});

export const result = (fields: Partial<SizingResult> = {}): SizingResult => ({
  ran_at: '2026-12-19T00:00:00Z', timezone: 'UTC', limits: null, tariff: null, annual_bill_before: null,
  annual_fixed_charges: null,
  data_quality: { start: '', end: '', days: 365, slots: 1, missing_slots: 0, missing_pct: 0, peak_kw: 1, mean_kw: 1, import_kwh: 1, pv_missing_pct: null, warnings: [] },
  baseline: outcome(), candidates_suggested: true, need: null,
  candidate_basis: { source: 'peak', power_factors: [], energy_factors: [], peak_fractions: [0.1, 0.2], durations_h: [1, 2] },
  candidates: [candidate()], recommended_index: null, recommended_by: null,
  best_npv_index: null, featured_index: 0, featured_months: [], featured_day: null, notes: [], ...fields,
});
