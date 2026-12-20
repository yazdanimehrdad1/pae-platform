// Plain-language explanations of a sizing result: how the sizes were found and chosen, and why
// each size meets the grid limits or not. Built only from the stored result. Pure: no React.
import type { SizingCandidateResult, SizingResult, SizingShortfall } from '@/api/types/optimizer';
import { formatKw, formatPct } from './results';

const number = new Intl.NumberFormat(undefined, { maximumFractionDigits: 0 });
const factor = new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 });

export interface ProcedureStep {
  title: string;
  lines: string[];
}

export interface SizeWhy {
  verdict: 'meets' | 'fails' | 'none'; // none: the study gave no limits
  lines: string[];
}

/** "Jul 31" from a local YYYY-MM-DD. */
export function formatDay(day: string): string {
  return new Date(`${day}T12:00:00Z`).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' });
}

/** "Jul 31, 18:30" in the study's time zone. */
export function formatMoment(iso: string, timeZone: string): string {
  return new Date(iso).toLocaleString('en-US', {
    timeZone, month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
  });
}

function hours(value: number): string {
  return `${number.format(value)} h a year`;
}

function sizeOf(candidate: SizingCandidateResult): string {
  return `${formatKw(candidate.power_kw)} / ${formatKw(candidate.energy_kwh, 'kWh')}`;
}

function times(values: number[]): string {
  return values.map(value => `${factor.format(value)}×`).join(', ');
}

function hasLimits(result: SizingResult): boolean {
  const limits = result.limits;
  return limits !== null && (limits.import_limit_kw !== null || limits.export_limit_kw !== null);
}

/** The four steps of the run, with its own numbers. */
export function procedureSteps(result: SizingResult): ProcedureStep[] {
  return [yearStep(result), sizesStep(result), simulationStep(result), choiceStep(result)];
}

function yearStep(result: SizingResult): ProcedureStep {
  const quality = result.data_quality;
  const limits = result.limits;
  const need = result.need;
  const lines = [
    `${number.format(quality.days)} days of 15-minute load${result.baseline.pv_kwh !== null ? ' and PV' : ''}, load peak ${formatKw(quality.peak_kw)}.`,
  ];
  if (!hasLimits(result) || !limits) {
    lines.push('No grid limits were given, so the run looks for the size that does the most for the site.');
  } else if (!need) {
    lines.push('Without a battery the site already stays within the limits all year.');
  } else {
    if (limits.import_limit_kw !== null && need.import_over_kw !== null) {
      lines.push(need.import_over_days
        ? `Without a battery, import goes over the ${formatKw(limits.import_limit_kw)} limit on ${need.import_over_days} days, by up to ${formatKw(need.import_over_kw)}. The worst day, ${formatDay(need.import_worst_day ?? '')}, is ${formatKw(need.import_worst_day_kwh, 'kWh')} over.`
        : `Without a battery, import stays under the ${formatKw(limits.import_limit_kw)} limit.`);
    }
    if (limits.export_limit_kw !== null && need.pv_over_kw !== null) {
      lines.push(need.pv_over_days
        ? `PV goes over the ${formatKw(limits.export_limit_kw)} export limit on ${need.pv_over_days} days, by up to ${formatKw(need.pv_over_kw)}: without a battery it is wasted. The worst day, ${formatDay(need.pv_worst_day ?? '')}, wastes ${formatKw(need.pv_worst_day_kwh, 'kWh')}.`
        : `PV stays under the ${formatKw(limits.export_limit_kw)} export limit.`);
    }
  }
  return { title: 'The year without a battery', lines };
}

function sizesStep(result: SizingResult): ProcedureStep {
  const basis = result.candidate_basis;
  const need = result.need;
  const count = result.candidates.length;
  const lines: string[] = [];
  if (basis.source === 'entered') {
    lines.push(`The sizes you entered: every power with every energy, ${count} sizes.`);
  } else if (basis.source === 'limits' && need) {
    lines.push(
      `The limits need about ${formatKw(need.power_kw)} of power (the largest excess) and ${formatKw(need.energy_kwh, 'kWh')} of energy (the worst day, plus the battery's losses and the charge it must keep unused).`,
      `Tried ${times(basis.power_factors)} that power with ${times(basis.energy_factors)} that energy: ${count} sizes, so the table shows where sizes start to pass.`,
    );
  } else {
    const fractions = basis.peak_fractions.map(value => formatPct(100 * value)).join(', ');
    lines.push(`${fractions} of the peak as power, each for ${basis.durations_h.join(', ')} hours: ${count} sizes.`);
  }
  return { title: 'The sizes tried', lines };
}

function simulationStep(result: SizingResult): ProcedureStep {
  const limits = result.limits;
  const hasPv = result.baseline.pv_kwh !== null;
  const lines = ['Each size runs the whole year, every 15 minutes, with the same rules:'];
  if (limits?.import_limit_kw !== null && limits?.import_limit_kw !== undefined) {
    lines.push(`1. Import above ${formatKw(limits.import_limit_kw)} is discharged away, as far as the battery's power and charge allow.`);
  } else {
    lines.push('1. The battery discharges to lower each month\'s import peak, as far as its power and charge allow.');
  }
  if (hasPv) {
    lines.push('2. It keeps the charge the next 24 hours need for that, and uses the rest to cover the load with stored PV.');
    lines.push(limits?.export_limit_kw !== null && limits?.export_limit_kw !== undefined
      ? '3. It charges PV that would go over the export limit first, then other surplus PV, leaving room for later the same day.'
      : '3. It charges surplus PV.');
    if (limits?.export_limit_kw !== null && limits?.export_limit_kw !== undefined) {
      lines.push('4. PV still over the export limit is wasted (curtailed).');
    }
  } else {
    lines.push('2. It recharges from the grid when import is below the target.');
  }
  lines.push('It knows the whole year in advance, so a real controller does at best this well.');
  return { title: 'Each size, simulated', lines };
}

function choiceStep(result: SizingResult): ProcedureStep {
  const candidates = result.candidates;
  const lines: string[] = [];
  if (hasLimits(result)) {
    const meeting = candidates.filter(candidate => candidate.outcome.meets_limits).length;
    lines.push(`${meeting} of ${candidates.length} sizes keep within the limits all year.`);
    if (result.recommended_index !== null) {
      const recommended = candidates[result.recommended_index];
      lines.push(result.recommended_by === 'capex'
        ? `Recommended: ${sizeOf(recommended)}, the cheapest of them.`
        : `Recommended: ${sizeOf(recommended)}, the smallest of them (least energy, then least power).`);
    } else {
      lines.push('None meets them: try larger sizes. The table says what each one lacks.');
    }
  } else if (result.best_npv_index !== null) {
    lines.push(`Shown: ${sizeOf(candidates[result.best_npv_index])}, the best value (highest NPV).`);
  } else {
    lines.push(`Shown: ${sizeOf(candidates[result.featured_index])}, the one that does the most (${result.baseline.pv_kwh !== null ? 'PV used on site' : 'peak reduction'}).`);
  }
  return { title: 'The choice', lines };
}

function importLine(shortfall: SizingShortfall, candidate: SizingCandidateResult, timeZone: string): string[] {
  const lines: string[] = [];
  if (shortfall.hours_power > 0 && shortfall.hours_energy > 0) {
    lines.push(`Power and energy too small: at ${formatMoment(shortfall.worst_time, timeZone)} it is ${formatKw(shortfall.worst_kw)} over the limit.`);
  } else if (shortfall.worst_cause === 'power') {
    lines.push(`Power too small: at ${formatMoment(shortfall.worst_time, timeZone)} the site needs ${formatKw(shortfall.worst_kw + candidate.power_kw)} above the limit, the battery gives at most ${formatKw(candidate.power_kw)}.`);
  } else {
    lines.push(`Energy too small: it runs empty on ${formatDay(shortfall.worst_day)} with ${formatKw(shortfall.worst_day_kwh, 'kWh')} still over the limit.`);
  }
  const parts: string[] = [];
  if (shortfall.hours_power > 0) parts.push(`${hours(shortfall.hours_power)} at full power`);
  if (shortfall.hours_energy > 0) parts.push(`${hours(shortfall.hours_energy)} empty`);
  lines.push(`Over the import limit: ${parts.join(', ')}.`);
  return lines;
}

function causeLabel(shortfall: SizingShortfall): string {
  if (shortfall.hours_power > 0 && shortfall.hours_energy > 0) return 'Power and energy too small';
  return shortfall.hours_power > 0 ? 'Power too small' : 'Energy too small';
}

function curtailmentLine(shortfall: SizingShortfall, candidate: SizingCandidateResult, allowedPct: number): string[] {
  // kWh first: a few hours a year round to 0.0%, which reads as nothing wasted.
  const share = candidate.outcome.pv_curtailed_pct ?? 0;
  const wasted = `${formatKw(candidate.outcome.pv_curtailed_kwh, 'kWh')} of PV a year (${share > 0 && share < 0.1 ? 'under 0.1%' : formatPct(share)}`;
  if (candidate.outcome.meets_limits) {
    return [`Wastes ${wasted}), within the ${formatPct(allowedPct)} allowed.`];
  }
  const causes: string[] = [];
  if (shortfall.hours_power > 0) causes.push(`${hours(shortfall.hours_power)} it already charges at full power`);
  if (shortfall.hours_energy > 0) causes.push(`${hours(shortfall.hours_energy)} it is full`);
  return [
    `${causeLabel(shortfall)} for the PV: wastes ${wasted}, allowed ${formatPct(allowedPct)}).`,
    `Over the export limit: ${causes.join(', ')}. Worst day ${formatDay(shortfall.worst_day)}, ${formatKw(shortfall.worst_day_kwh, 'kWh')} wasted.`,
  ];
}

/** Why one size meets the limits or not. */
export function sizeWhy(result: SizingResult, index: number): SizeWhy {
  const candidate = result.candidates[index];
  const verdict = candidate.verdict;
  if (!verdict) return { verdict: 'none', lines: [] };
  const lines: string[] = [];
  if (verdict.import_shortfall) lines.push(...importLine(verdict.import_shortfall, candidate, result.timezone));
  if (verdict.curtailment_shortfall) {
    lines.push(...curtailmentLine(verdict.curtailment_shortfall, candidate, result.limits?.allowed_pv_curtailment_pct ?? 0));
  }
  if (verdict.meets_limits) {
    lines.unshift(...marginLines(verdict, candidate));
    if (index === result.recommended_index) {
      lines.push(result.recommended_by === 'capex' ? 'Recommended: the cheapest size that meets the limits.' : 'Recommended: the smallest size that meets the limits.');
    } else if (result.recommended_index !== null) {
      lines.push(largerThan(candidate, result.candidates[result.recommended_index], result.recommended_by));
    }
  }
  return { verdict: verdict.meets_limits ? 'meets' : 'fails', lines };
}

/** How much a passing size has to spare: on its hardest day for each limit, the energy and
 * power it used against what it has. */
function marginLines(verdict: NonNullable<SizingCandidateResult['verdict']>, candidate: SizingCandidateResult): string[] {
  const lines = ['Holds the limits all year.'];
  if (verdict.hold_day !== null && verdict.hold_day_kwh !== null && verdict.hold_peak_kw !== null) {
    lines.push(`Import peaks: on the hardest day (${formatDay(verdict.hold_day)}) it delivers ${formatKw(verdict.hold_day_kwh, 'kWh')} of the ${formatKw(verdict.deliverable_kwh, 'kWh')} it can, at up to ${formatKw(verdict.hold_peak_kw)} of its ${formatKw(candidate.power_kw)}.`);
  }
  if (verdict.store_day !== null && verdict.store_day_kwh !== null && verdict.store_peak_kw !== null) {
    lines.push(`PV over the export limit: on the hardest day (${formatDay(verdict.store_day)}) it stores ${formatKw(verdict.store_day_kwh, 'kWh')} of the ${formatKw(verdict.storable_kwh, 'kWh')} it can take, at up to ${formatKw(verdict.store_peak_kw)} of its ${formatKw(candidate.power_kw)}.`);
  }
  return lines;
}

function largerThan(
  candidate: SizingCandidateResult,
  recommended: SizingCandidateResult,
  recommendedBy: SizingResult['recommended_by'],
): string {
  if (recommendedBy === 'capex' && candidate.capex !== null && recommended.capex !== null) {
    return `Also meets them, for ${number.format(candidate.capex - recommended.capex)} more than the recommended size.`;
  }
  const change = (value: number, base: number) => {
    const pct = Math.round(100 * (value / base - 1));
    return pct === 0 ? 'the same' : `${pct > 0 ? '+' : ''}${pct}%`;
  };
  return `Also meets them, larger than needed (power ${change(candidate.power_kw, recommended.power_kw)}, energy ${change(candidate.energy_kwh, recommended.energy_kwh)}).`;
}
