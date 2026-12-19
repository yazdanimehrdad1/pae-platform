// The study form's state (strings, as typed) and its conversion to and from the optimizer's
// StudyInputs. Pure: no React.
import type {
  BatteryAssumptions,
  FinanceAssumptions,
  ManualSample,
  PeakShavingTariff,
  SizingStudy,
  SizingStudyInputs,
} from '@/api/types/optimizer';

export type LoadKind = 'none' | 'historian' | 'manual';

export interface ComponentDraft {
  deviceId: string;
  pointId: string;
  label: string;
  sign: 1 | -1;
}

export interface StudyDraft {
  name: string;
  timezone: string; // '' = the site's (historian) or UTC (manual)
  loadKind: LoadKind;
  siteId: string;
  components: ComponentDraft[];
  startDate: string; // YYYY-MM-DD, UTC midnight
  endDate: string; // YYYY-MM-DD, exclusive, UTC midnight
  manualCsv: string;
  demandCharge: string;
  energyPrice: string;
  exportPrice: string;
  energyCost: string;
  powerCost: string;
  fixedCost: string;
  efficiencyPct: string;
  minSocPct: string;
  maxSocPct: string;
  omPct: string;
  fadePct: string;
  lifetimeYears: string;
  discountRatePct: string;
  powersKw: string; // comma-separated, '' = suggested
  energiesKwh: string;
}

/** A new study: no data, no prices; the battery's technical values and the finance values start
 * at common defaults the user can change. */
export function emptyDraft(name = 'New sizing study'): StudyDraft {
  return {
    name,
    timezone: '',
    loadKind: 'none',
    siteId: '',
    components: [],
    startDate: '',
    endDate: '',
    manualCsv: '',
    demandCharge: '',
    energyPrice: '',
    exportPrice: '0',
    energyCost: '',
    powerCost: '',
    fixedCost: '0',
    efficiencyPct: '88',
    minSocPct: '10',
    maxSocPct: '95',
    omPct: '1.5',
    fadePct: '2',
    lifetimeYears: '15',
    discountRatePct: '8',
    powersKw: '',
    energiesKwh: '',
  };
}

const text = (value: number | null | undefined) => (value === null || value === undefined ? '' : String(value));

export function samplesToCsv(samples: ManualSample[]): string {
  return ['time,kw', ...samples.map(sample => `${sample.time},${sample.kw}`)].join('\n');
}

export function toDraft(study: SizingStudy): StudyDraft {
  const { inputs } = study;
  const draft = emptyDraft(study.name);
  draft.timezone = inputs.timezone ?? '';
  const load = inputs.load;
  if (load && load.kind === 'historian') {
    draft.loadKind = 'historian';
    draft.siteId = String(load.site_id);
    draft.components = load.components.map(component => ({
      deviceId: String(component.device_id),
      pointId: String(component.point_id),
      label: component.label ?? '',
      sign: component.sign === -1 ? -1 : 1,
    }));
    draft.startDate = load.start.slice(0, 10);
    draft.endDate = load.end.slice(0, 10);
  } else if (load && load.kind === 'manual') {
    draft.loadKind = 'manual';
    draft.manualCsv = samplesToCsv(load.samples);
  }
  if (inputs.tariff) {
    draft.demandCharge = text(inputs.tariff.demand_charge_per_kw_month);
    draft.energyPrice = text(inputs.tariff.energy_price_per_kwh);
    draft.exportPrice = text(inputs.tariff.export_price_per_kwh);
  }
  if (inputs.battery) {
    const battery = inputs.battery;
    draft.energyCost = text(battery.energy_cost_per_kwh);
    draft.powerCost = text(battery.power_cost_per_kw);
    draft.fixedCost = text(battery.fixed_cost);
    draft.efficiencyPct = text(battery.round_trip_efficiency_pct);
    draft.minSocPct = text(battery.min_soc_pct);
    draft.maxSocPct = text(battery.max_soc_pct);
    draft.omPct = text(battery.annual_om_pct_of_capex);
    draft.fadePct = text(battery.annual_capacity_fade_pct);
  }
  if (inputs.finance) {
    draft.lifetimeYears = text(inputs.finance.lifetime_years);
    draft.discountRatePct = text(inputs.finance.discount_rate_pct);
  }
  draft.powersKw = (inputs.candidates?.power_kw ?? []).join(', ');
  draft.energiesKwh = (inputs.candidates?.energy_kwh ?? []).join(', ');
  return draft;
}

/** A number the user typed: null when empty, NaN when not a number. */
function numberOf(value: string): number | null {
  const trimmed = value.trim();
  return trimmed === '' ? null : Number(trimmed);
}

function numberList(value: string): number[] {
  return value.split(/[,;\s]+/).filter(Boolean).map(Number);
}

/** A time in a CSV line: an ISO time; one without an offset is read as UTC. */
function csvTime(value: string): string | null {
  const trimmed = value.trim().replace(' ', 'T');
  const hasOffset = /([zZ]|[+-]\d\d:?\d\d)$/.test(trimmed);
  const parsed = new Date(hasOffset ? trimmed : `${trimmed}Z`);
  return Number.isNaN(parsed.getTime()) ? null : parsed.toISOString();
}

/** CSV of `time,kw` lines (a header line is skipped). */
export function parseProfileCsv(csv: string): { samples: ManualSample[]; errors: string[] } {
  const samples: ManualSample[] = [];
  const errors: string[] = [];
  csv.split(/\r?\n/).forEach((line, index) => {
    if (!line.trim()) return;
    const [timeText = '', kwText = ''] = line.split(/[,;\t]/);
    const time = csvTime(timeText);
    const kw = Number(kwText.trim());
    if (time === null || kwText.trim() === '' || Number.isNaN(kw)) {
      if (index === 0) return; // a header
      if (errors.length < 5) errors.push(`Line ${index + 1}: "${line.slice(0, 60)}" isn't "time,kW".`);
      return;
    }
    samples.push({ time, kw });
  });
  return { samples, errors };
}

/** The inputs to save, and what's wrong with what was typed. Incomplete sections are left out
 * (null): the checklist then says what's missing. */
export function toInputs(draft: StudyDraft): { inputs: SizingStudyInputs; errors: string[] } {
  const errors: string[] = [];
  const inputs: SizingStudyInputs = { objective: 'peak_shaving', timezone: draft.timezone.trim() || null };

  if (draft.loadKind === 'historian') {
    const components = draft.components.filter(component => component.pointId);
    if (draft.siteId && components.length > 0 && draft.startDate && draft.endDate) {
      inputs.load = {
        kind: 'historian',
        site_id: Number(draft.siteId),
        components: components.map(component => ({
          device_id: Number(component.deviceId),
          point_id: Number(component.pointId),
          label: component.label,
          sign: component.sign,
        })),
        start: `${draft.startDate}T00:00:00Z`,
        end: `${draft.endDate}T00:00:00Z`,
      };
      if (draft.endDate <= draft.startDate) errors.push('The history must end after it starts.');
    }
  } else if (draft.loadKind === 'manual' && draft.manualCsv.trim()) {
    const { samples, errors: csvErrors } = parseProfileCsv(draft.manualCsv);
    errors.push(...csvErrors);
    if (samples.length >= 2) inputs.load = { kind: 'manual', samples };
    else errors.push('The profile needs at least two "time,kW" lines.');
  }

  const demandCharge = numberOf(draft.demandCharge);
  const energyPrice = numberOf(draft.energyPrice);
  if (demandCharge !== null && energyPrice !== null) {
    const tariff: PeakShavingTariff = {
      demand_charge_per_kw_month: demandCharge,
      energy_price_per_kwh: energyPrice,
      export_price_per_kwh: numberOf(draft.exportPrice) ?? 0,
    };
    inputs.tariff = tariff;
  }

  const energyCost = numberOf(draft.energyCost);
  const powerCost = numberOf(draft.powerCost);
  if (energyCost !== null && powerCost !== null) {
    const battery: BatteryAssumptions = {
      energy_cost_per_kwh: energyCost,
      power_cost_per_kw: powerCost,
      fixed_cost: numberOf(draft.fixedCost) ?? 0,
      round_trip_efficiency_pct: numberOf(draft.efficiencyPct) ?? 88,
      min_soc_pct: numberOf(draft.minSocPct) ?? 10,
      max_soc_pct: numberOf(draft.maxSocPct) ?? 95,
      annual_om_pct_of_capex: numberOf(draft.omPct) ?? 1.5,
      annual_capacity_fade_pct: numberOf(draft.fadePct) ?? 2,
    };
    inputs.battery = battery;
  }

  const lifetime = numberOf(draft.lifetimeYears);
  const discount = numberOf(draft.discountRatePct);
  if (lifetime !== null && discount !== null) {
    const finance: FinanceAssumptions = { lifetime_years: lifetime, discount_rate_pct: discount };
    inputs.finance = finance;
  }

  const powers = numberList(draft.powersKw);
  const energies = numberList(draft.energiesKwh);
  if (powers.some(Number.isNaN) || energies.some(Number.isNaN)) {
    errors.push('Sizes must be numbers separated by commas.');
  } else if (powers.length > 0 !== energies.length > 0) {
    errors.push('Enter both power and energy sizes, or neither (then they are suggested).');
  } else {
    inputs.candidates = { power_kw: powers, energy_kwh: energies };
  }

  const typed = [
    draft.demandCharge, draft.energyPrice, draft.exportPrice, draft.energyCost, draft.powerCost,
    draft.fixedCost, draft.efficiencyPct, draft.minSocPct, draft.maxSocPct, draft.omPct, draft.fadePct,
    draft.lifetimeYears, draft.discountRatePct,
  ];
  if (typed.some(value => Number.isNaN(numberOf(value)))) errors.push('Every price and percentage must be a number.');
  return { inputs, errors };
}
