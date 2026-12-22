import { describe, expect, it } from 'vitest';
import { featuredTitle, formatAmount, formatKw, resultColumns } from '@/features/sizing/lib/results';
import { candidate, outcome, result } from '../fixtures';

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
