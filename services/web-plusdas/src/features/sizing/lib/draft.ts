// The study form's state (strings, as typed) and its conversion to and from the optimizer's
// StudyInputs. Pure: no React.
import type {
  BatteryAssumptions,
  FinanceAssumptions,
  ManualSample,
  SizingStudy,
  SizingProfilePreviewRequest,
  SizingStudyInputs,
  TypicalLoadType,
  TypicalPvClimate,
} from '@/api/types/optimizer';

export type LoadKind = 'none' | 'historian' | 'manual' | 'typical';
export type PvKind = 'none' | 'historian' | 'manual' | 'typical';

/** The weather a typical (estimated) PV profile assumes, with a rough yearly yield. */
export const TYPICAL_PV_CLIMATE_LABELS: Record<TypicalPvClimate, string> = {
  sunny: 'Sunny (deserts, ~1800 kWh/kWp a year)',
  average: 'Average (California, Mediterranean, ~1500)',
  cloudy: 'Cloudy (northern Europe, ~950)',
};

/** The load types a typical (estimated) profile can take, as the form names them. */
export const TYPICAL_LOAD_TYPE_LABELS: Record<TypicalLoadType, string> = {
  office: 'Office',
  retail: 'Retail',
  warehouse: 'Warehouse',
  factory_1_shift: 'Factory, 1 shift',
  factory_2_shift: 'Factory, 2 shifts',
  factory_3_shift: 'Factory, 3 shifts (24/7)',
  hospital: 'Hospital',
  school: 'School',
  ev_charging: 'EV charging (public / workplace)',
};

/** The draft patch that fills an empty time zone with the browser's: a typical profile runs on
 * the local clock, so it needs one (the user can change it). */
export function timezoneDefault(draft: StudyDraft, browserZone: string): Partial<StudyDraft> {
  return draft.timezone.trim() ? {} : { timezone: browserZone };
}

/** The profile part of the draft for the data preview; null until the load is complete. */
export function previewRequest(draft: StudyDraft): SizingProfilePreviewRequest | null {
  const { inputs } = toInputs(draft);
  if (!inputs.load) return null;
  return { timezone: inputs.timezone ?? null, load: inputs.load, pv: inputs.pv ?? null };
}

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
  typicalType: TypicalLoadType | '';
  typicalMinKw: string;
  typicalMaxKw: string;
  typicalYear: string;
  // PV (optional): with it, the load is the site's consumption before PV.
  pvKind: PvKind;
  pvSiteId: string;
  pvComponents: ComponentDraft[];
  pvStartDate: string;
  pvEndDate: string;
  pvCsv: string;
  pvTypicalKwp: string;
  pvLatitude: string;
  pvLongitude: string;
  pvClimate: TypicalPvClimate;
  pvTiltDeg: string; // '' = the latitude, at most 35
  pvAzimuthDeg: string; // '' = facing the equator
  // Grid limits (optional), kW; '' = no limit.
  importLimitKw: string;
  exportLimitKw: string;
  allowedCurtailmentPct: string;
  // A version of a library tariff (null: none picked yet).
  tariffId: number | null;
  tariffVersion: number | null;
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
    typicalType: '',
    typicalMinKw: '',
    typicalMaxKw: '',
    // The last full year: its weekdays and weekends fall on their real dates.
    typicalYear: String(new Date().getUTCFullYear() - 1),
    pvKind: 'none',
    pvSiteId: '',
    pvComponents: [],
    pvStartDate: '',
    pvEndDate: '',
    pvCsv: '',
    pvTypicalKwp: '',
    pvLatitude: '',
    pvLongitude: '',
    pvClimate: 'average',
    pvTiltDeg: '',
    pvAzimuthDeg: '',
    importLimitKw: '',
    exportLimitKw: '',
    allowedCurtailmentPct: '0',
    tariffId: null,
    tariffVersion: null,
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
  } else if (load && load.kind === 'typical') {
    draft.loadKind = 'typical';
    draft.typicalType = load.load_type;
    draft.typicalMinKw = text(load.min_kw);
    draft.typicalMaxKw = text(load.max_kw);
    draft.typicalYear = String(load.year);
  }
  const pv = inputs.pv;
  if (pv && pv.kind === 'historian') {
    draft.pvKind = 'historian';
    draft.pvSiteId = String(pv.site_id);
    draft.pvComponents = pv.components.map(component => ({
      deviceId: String(component.device_id),
      pointId: String(component.point_id),
      label: component.label ?? '',
      sign: component.sign === -1 ? -1 : 1,
    }));
    draft.pvStartDate = pv.start.slice(0, 10);
    draft.pvEndDate = pv.end.slice(0, 10);
  } else if (pv && pv.kind === 'manual') {
    draft.pvKind = 'manual';
    draft.pvCsv = samplesToCsv(pv.samples);
  } else if (pv && pv.kind === 'typical') {
    draft.pvKind = 'typical';
    draft.pvTypicalKwp = text(pv.capacity_kwp);
    draft.pvLatitude = text(pv.latitude);
    draft.pvLongitude = text(pv.longitude);
    draft.pvClimate = pv.climate ?? 'average';
    draft.pvTiltDeg = text(pv.tilt_deg);
    draft.pvAzimuthDeg = text(pv.azimuth_deg);
  }
  if (inputs.grid) {
    draft.importLimitKw = text(inputs.grid.import_limit_kw);
    draft.exportLimitKw = text(inputs.grid.export_limit_kw);
    draft.allowedCurtailmentPct = text(inputs.grid.allowed_pv_curtailment_pct ?? 0);
  }
  if (inputs.tariff) {
    draft.tariffId = inputs.tariff.tariff_id;
    draft.tariffVersion = inputs.tariff.version;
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
  } else if (draft.loadKind === 'typical' && draft.typicalType) {
    const minKw = numberOf(draft.typicalMinKw);
    const maxKw = numberOf(draft.typicalMaxKw);
    const year = numberOf(draft.typicalYear);
    if ([minKw, maxKw, year].some(value => value !== null && !Number.isFinite(value))) {
      errors.push('Min kW, max kW and the year must be numbers.');
    } else if (minKw !== null && maxKw !== null && year !== null) {
      if (minKw < 0 || maxKw <= minKw) errors.push('Max kW must be above min kW (and min kW at least 0).');
      else inputs.load = { kind: 'typical', load_type: draft.typicalType, min_kw: minKw, max_kw: maxKw, year: Math.trunc(year) };
    }
  }

  if (draft.pvKind === 'historian') {
    const components = draft.pvComponents.filter(component => component.deviceId && component.pointId);
    if (draft.pvSiteId && components.length > 0 && draft.pvStartDate && draft.pvEndDate) {
      inputs.pv = {
        kind: 'historian',
        site_id: Number(draft.pvSiteId),
        components: components.map(component => ({
          device_id: Number(component.deviceId),
          point_id: Number(component.pointId),
          label: component.label,
          sign: component.sign,
        })),
        start: `${draft.pvStartDate}T00:00:00Z`,
        end: `${draft.pvEndDate}T00:00:00Z`,
      };
      if (draft.pvEndDate <= draft.pvStartDate) errors.push('The PV history must end after it starts.');
    }
  } else if (draft.pvKind === 'manual' && draft.pvCsv.trim()) {
    const { samples, errors: csvErrors } = parseProfileCsv(draft.pvCsv);
    errors.push(...csvErrors.map(error => `PV: ${error}`));
    if (samples.length >= 2) inputs.pv = { kind: 'manual', samples };
    else errors.push('The PV profile needs at least two "time,kW" lines.');
  } else if (draft.pvKind === 'typical') {
    const capacity = numberOf(draft.pvTypicalKwp);
    const latitude = numberOf(draft.pvLatitude);
    const longitude = numberOf(draft.pvLongitude);
    const tilt = numberOf(draft.pvTiltDeg);
    const azimuth = numberOf(draft.pvAzimuthDeg);
    const fields = [capacity, latitude, longitude, tilt, azimuth];
    if (fields.some(value => value !== null && !Number.isFinite(value))) {
      errors.push('PV: kWp, latitude, longitude, tilt and azimuth must be numbers.');
    } else if (capacity !== null && latitude !== null && longitude !== null) {
      const before = errors.length;
      if (!(capacity > 0)) errors.push('PV: the size must be above 0 kWp.');
      if (Math.abs(latitude) > 90) errors.push('PV: the latitude must be between -90 and 90.');
      if (Math.abs(longitude) > 180) errors.push('PV: the longitude must be between -180 and 180.');
      if (tilt !== null && (tilt < 0 || tilt > 90)) errors.push('PV: the tilt must be 0 to 90 degrees.');
      if (azimuth !== null && (azimuth < 0 || azimuth >= 360)) errors.push('PV: the azimuth must be 0 to 359 degrees.');
      if (errors.length === before) {
        inputs.pv = {
          kind: 'typical',
          capacity_kwp: capacity,
          latitude,
          longitude,
          climate: draft.pvClimate,
          tilt_deg: tilt,
          azimuth_deg: azimuth,
        };
      }
    }
  }

  const importLimit = numberOf(draft.importLimitKw);
  const exportLimit = numberOf(draft.exportLimitKw);
  const allowedCurtailment = numberOf(draft.allowedCurtailmentPct) ?? 0;
  if (importLimit !== null && !(importLimit > 0)) errors.push('The import limit must be above 0 kW.');
  if (exportLimit !== null && !(exportLimit >= 0)) errors.push('The export limit must be 0 kW or more.');
  if (!(allowedCurtailment >= 0 && allowedCurtailment <= 100)) errors.push('The allowed PV waste is a percentage from 0 to 100.');
  if (importLimit !== null || exportLimit !== null) {
    inputs.grid = { import_limit_kw: importLimit, export_limit_kw: exportLimit, allowed_pv_curtailment_pct: allowedCurtailment };
  }

  if (draft.tariffId !== null && draft.tariffVersion !== null) {
    inputs.tariff = { tariff_id: draft.tariffId, version: draft.tariffVersion };
  }

  // Performance always (defaults when empty); costs only when entered (then capex, NPV, payback).
  {
    const battery: BatteryAssumptions = {
      energy_cost_per_kwh: numberOf(draft.energyCost),
      power_cost_per_kw: numberOf(draft.powerCost),
      fixed_cost: numberOf(draft.fixedCost) ?? 0,
      round_trip_efficiency_pct: numberOf(draft.efficiencyPct) ?? 88,
      min_soc_pct: numberOf(draft.minSocPct) ?? 10,
      max_soc_pct: numberOf(draft.maxSocPct) ?? 95,
      annual_om_pct_of_capex: numberOf(draft.omPct) ?? 1.5,
      annual_capacity_fade_pct: numberOf(draft.fadePct) ?? 2,
    };
    inputs.battery = battery;
  }

  {
    const finance: FinanceAssumptions = {
      lifetime_years: numberOf(draft.lifetimeYears) ?? 15,
      discount_rate_pct: numberOf(draft.discountRatePct) ?? 8,
    };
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
    draft.energyCost, draft.powerCost,
    draft.fixedCost, draft.efficiencyPct, draft.minSocPct, draft.maxSocPct, draft.omPct, draft.fadePct,
    draft.lifetimeYears, draft.discountRatePct, draft.importLimitKw, draft.exportLimitKw, draft.allowedCurtailmentPct,
  ];
  if (typed.some(value => Number.isNaN(numberOf(value)))) errors.push('Every price and percentage must be a number.');
  return { inputs, errors };
}
