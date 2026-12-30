// The formulation pages: the problem behind a run, written out by the optimizer. Pure helpers
// for picking a re-plan and a slot, and for reading the per-slot rows. No React.
import type {
  BacktestRequest,
  ConstraintInstance,
  FormulationConstraint,
  FormulationParameter,
  LpFormulation,
} from '@/api/types/optimizer';

const MINUTE_MS = 60 * 1000;

/** What the Run optimization page hands to the formulation page (router state). */
export interface FormulationState {
  request: BacktestRequest;
}

export function isFormulationState(value: unknown): value is FormulationState {
  if (typeof value !== 'object' || value === null || !('request' in value)) return false;
  const { request } = value;
  return typeof request === 'object' && request !== null && 'start' in request && 'batteries' in request;
}

/** When each re-plan of a run starts (re-plan i starts i × resolve minutes after the first). */
export function replanStarts(firstStart: string, solveCount: number, resolveEveryMinutes: number): number[] {
  const first = Date.parse(firstStart);
  return Array.from({ length: solveCount }, (_, index) => first + index * resolveEveryMinutes * MINUTE_MS);
}

/** The rows of a constraint for one slot. A constraint that isn't per slot shows all its rows. */
export function instancesAt(constraint: FormulationConstraint, slot: number): ConstraintInstance[] {
  if (constraint.instances.every(instance => instance.slot === null)) return constraint.instances;
  return constraint.instances.filter(instance => instance.slot === slot);
}

/** A parameter's value as the page prints it ("not set" when the problem has none). */
export function parameterValue(parameter: FormulationParameter): string {
  if (parameter.value === null || parameter.value === undefined) return 'not set';
  const value = Number.isInteger(parameter.value) ? String(parameter.value) : String(Number(parameter.value.toPrecision(6)));
  return parameter.unit ? `${value} ${parameter.unit}` : value;
}

export interface SlotRow {
  slot: number;
  time: number;
  loadKw: number;
  pvKw: number;
  importPrice: number;
  exportPrice: number;
  periods: string[]; // the demand periods (p0, p1, ...) whose hours include the slot
}

/** The horizon's per-slot parameters, one row per slot, with the demand periods it falls in. */
export function slotRows(formulation: Pick<LpFormulation, 'series' | 'demand_periods'>): SlotRow[] {
  const { series } = formulation;
  const periodsBySlot = new Map<number, string[]>();
  for (const period of formulation.demand_periods) {
    for (const slot of period.slots) periodsBySlot.set(slot, [...(periodsBySlot.get(slot) ?? []), period.symbol]);
  }
  return series.times.map((time, slot) => ({
    slot,
    time: Date.parse(time),
    loadKw: series.load_kw[slot],
    pvKw: series.pv_kw[slot],
    importPrice: series.import_price_per_kwh[slot],
    exportPrice: series.export_price_per_kwh[slot],
    periods: periodsBySlot.get(slot) ?? [],
  }));
}

/** Keeps a slot inside the horizon. */
export function clampSlot(slot: number, slotCount: number): number {
  if (!Number.isFinite(slot)) return 0;
  return Math.min(Math.max(Math.trunc(slot), 0), Math.max(slotCount - 1, 0));
}

/** A solver residual (a gap or a violation): 0, or 3 significant figures in scientific form,
 * since these are tiny and their size is the point. Not reported: an em dash. */
export function formatResidual(value: number | null | undefined): string {
  if (value === null || value === undefined) return '—';
  if (value === 0) return '0';
  return value.toExponential(2);
}

const HOUR_MS = 60 * MINUTE_MS;
const DAY_MS = 24 * HOUR_MS;

/** How much of the run the horizon chart shows around the re-plan. */
export type ChartSpan = 'replan' | 'week' | 'run';

export const CHART_SPAN_LABELS: Record<ChartSpan, string> = {
  replan: 'This re-plan (what it solved)',
  week: 'A week around it',
  run: 'The whole run',
};

const WEEK_DAYS = 7;
// Where the re-plan sits in the week view: this many days of the run before it.
const WEEK_DAYS_BEFORE = 3;

/** The lines of the horizon chart. */
export type HorizonSeriesKey = 'load' | 'pv' | 'forecastLoad' | 'forecastPv' | 'importPrice' | 'exportPrice';

export const HORIZON_SERIES_KEYS: readonly HorizonSeriesKey[] = ['load', 'pv', 'forecastLoad', 'forecastPv', 'importPrice', 'exportPrice'];

export const HORIZON_SERIES_LABELS: Record<HorizonSeriesKey, string> = {
  load: 'Load, actual (kW)',
  pv: 'PV, actual (kW)',
  forecastLoad: 'Load the re-plan saw (kW)',
  forecastPv: 'PV the re-plan saw (kW)',
  importPrice: 'Import price ($/kWh)',
  exportPrice: 'Export price ($/kWh)',
};

/** One time of the horizon chart. The forecasts exist only inside the re-plan's horizon. */
export interface HorizonChartRow {
  time: number;
  load: number;
  pv: number;
  importPrice: number;
  exportPrice: number;
  forecastLoad: number | null;
  forecastPv: number | null;
}

/** The re-plan's horizon in ms: [start, end), end being the end of its last slot. */
export function horizonWindow(formulation: Pick<LpFormulation, 'series' | 'slot_hours'>): { start: number; end: number } {
  const { times } = formulation.series;
  const start = Date.parse(times[0]);
  return { start, end: Date.parse(times[times.length - 1]) + formulation.slot_hours * HOUR_MS };
}

/** The chart's rows for a span: the run's actual load, PV and prices, with the forecast the
 * re-plan solved laid over its own horizon. A week starts WEEK_DAYS_BEFORE days before the
 * re-plan, moved to stay inside the run. */
export function horizonChartRows(
  formulation: Pick<LpFormulation, 'series' | 'run_series' | 'slot_hours'>,
  span: ChartSpan,
): HorizonChartRow[] {
  const run = formulation.run_series;
  const window = horizonWindow(formulation);
  const runStart = Date.parse(run.times[0]);
  const runEnd = Date.parse(run.times[run.times.length - 1]) + formulation.slot_hours * HOUR_MS;
  let from = window.start;
  let to = window.end;
  if (span === 'run') {
    from = runStart;
    to = runEnd;
  } else if (span === 'week') {
    from = Math.max(runStart, window.start - WEEK_DAYS_BEFORE * DAY_MS);
    to = Math.min(runEnd, from + WEEK_DAYS * DAY_MS);
    from = Math.max(runStart, to - WEEK_DAYS * DAY_MS);
  }
  const forecastAt = new Map(formulation.series.times.map((time, slot) => [Date.parse(time), slot]));
  const rows: HorizonChartRow[] = [];
  run.times.forEach((time, index) => {
    const at = Date.parse(time);
    if (at < from || at >= to) return;
    const slot = forecastAt.get(at);
    rows.push({
      time: at,
      load: run.load_kw[index],
      pv: run.pv_kw[index],
      importPrice: run.import_price_per_kwh[index],
      exportPrice: run.export_price_per_kwh[index],
      forecastLoad: slot === undefined ? null : formulation.series.load_kw[slot],
      forecastPv: slot === undefined ? null : formulation.series.pv_kw[slot],
    });
  });
  return rows;
}

/** The horizon slot a chart time falls in; null outside the re-plan's horizon. */
export function slotAtTime(formulation: Pick<LpFormulation, 'series' | 'slot_hours'>, time: number): number | null {
  const window = horizonWindow(formulation);
  if (time < window.start || time >= window.end) return null;
  return Math.floor((time - window.start) / (formulation.slot_hours * HOUR_MS));
}

/** One bar of the objective's waterfall: where the running total goes from and to. */
export interface WaterfallStep {
  name: string;
  value: number;
  from: number;
  to: number;
}

/** The objective's terms as a waterfall: each term moves the running total from 0 to the total
 * (a cost to the right, a credit to the left). Terms without a value are left out. */
export function objectiveWaterfall(terms: { name: string; value?: number | null }[]): WaterfallStep[] {
  let running = 0;
  const steps: WaterfallStep[] = [];
  for (const term of terms) {
    if (term.value === null || term.value === undefined) continue;
    steps.push({ name: term.name, value: term.value, from: running, to: running + term.value });
    running += term.value;
  }
  return steps;
}
