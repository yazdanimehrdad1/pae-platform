// The EMS backtest of a sized battery: its request from a saved study and a chosen size, and its
// result shaped for the page. Pure: no React.
import type {
  BacktestRequest,
  BacktestResponse,
  BacktestRun,
  BacktestRunName,
  SizingStudyInputs,
} from '@/api/types/optimizer';
import { fromZonedInput, toZonedInput } from '@/shared/lib/zonedTime';

export const BACKTEST_MAX_DAYS = 31;
export const BACKTEST_DEFAULT_DAYS = 7;
export const BACKTEST_RESOLVE_MINUTES = [15, 30, 60, 120, 240] as const;
// The plan looks two days ahead, like the optimizer's default.
export const BACKTEST_HORIZON_HOURS = 48;
const DAY_MS = 24 * 60 * 60 * 1000;
// The optimizer's own defaults, for a study without battery assumptions.
const BATTERY_DEFAULTS = { round_trip_efficiency_pct: 88, min_soc_pct: 10, max_soc_pct: 95 };

export const RUN_HELP: Record<BacktestRunName, string> = {
  no_battery: 'The site as it is: the bill to beat.',
  rule_based: 'Simple rules: store PV surplus, shave above the month’s peak, shift cheap to expensive hours.',
  lp_persistence: 'The optimizer as it would run on site: re-plans over a rolling horizon, forecasting each slot as yesterday’s.',
  lp_perfect_forecast: 'The same optimizer told the future: what better forecasts could still win.',
  perfect_hindsight: 'One plan over the whole period with everything known: the ceiling no real EMS reaches.',
};

export interface BacktestDraft {
  candidateIndex: number | 'custom';
  powerKw: string;
  energyKwh: string;
  startDate: string; // YYYY-MM-DD in the study's billing time zone
  days: string;
  resolveMinutes: number;
}

/** A battery size to replay (a sizing result's candidates have this shape). */
export interface BacktestSize {
  power_kw: number;
  energy_kwh: number;
}

/** What the load data covers, as the data preview reports it. */
export interface BacktestDataSpan {
  start: string;
  end: string;
  timezone: string;
}

/** The local dates a replay may cover, from the data span. */
export function backtestDateRange(span: BacktestDataSpan): BacktestDateRange {
  return { first: firstBacktestDate(span.start, span.timezone), last: lastBacktestDate(span.end, span.timezone) };
}

/** The featured size (or none: the user types one), from the second day of the data (the first
 * is the forecast's warm-up), at most a week. */
export function defaultBacktestDraft(sizes: BacktestSize[], featuredIndex: number | null, span: BacktestDataSpan): BacktestDraft {
  const featured = featuredIndex === null ? undefined : sizes[featuredIndex];
  const startDate = firstBacktestDate(span.start, span.timezone);
  const available = startDate ? Math.floor((Date.parse(span.end) - Date.parse(fromZonedInput(`${startDate}T00:00`, span.timezone))) / DAY_MS) : 0;
  return {
    candidateIndex: featured && featuredIndex !== null ? featuredIndex : 'custom',
    powerKw: featured ? String(featured.power_kw) : '',
    energyKwh: featured ? String(featured.energy_kwh) : '',
    startDate,
    days: String(Math.max(1, Math.min(BACKTEST_DEFAULT_DAYS, available))),
    resolveMinutes: 60,
  };
}

/** The local date one day after the data's first local midnight. */
export function firstBacktestDate(dataStart: string, timeZone: string): string {
  if (!dataStart) return '';
  const wall = toZonedInput(dataStart, timeZone);
  const firstMidnight = wall.endsWith('T00:00') ? wall.slice(0, 10) : nextDate(wall.slice(0, 10));
  return nextDate(firstMidnight);
}

/** The last local date the data covers in full (the data ends at its `end`, exclusive). */
export function lastBacktestDate(dataEnd: string, timeZone: string): string {
  if (!dataEnd) return '';
  const wall = toZonedInput(dataEnd, timeZone);
  return addDays(wall.slice(0, 10), -1);
}

/** The local dates a replay may cover: the day after the warm-up day through the data's last full day. */
export interface BacktestDateRange {
  first: string;
  last: string;
}

function nextDate(date: string): string {
  return addDays(date, 1);
}

function addDays(date: string, dayCount: number): string {
  return new Date(Date.parse(`${date}T00:00:00Z`) + dayCount * DAY_MS).toISOString().slice(0, 10);
}

/** What a saved study still lacks for the optimization (empty: it can run). The battery's size is
 * picked on the page, so only the study's own inputs count. */
export function studyGaps(inputs: SizingStudyInputs): string[] {
  const gaps: string[] = [];
  if (!inputs.load) gaps.push('a load profile');
  if (!inputs.tariff) gaps.push('a tariff (the optimization bills against it)');
  return gaps;
}

/** The request for this size, or what's wrong with the draft. The study's saved inputs give the
 * load, PV, tariff, limits and battery performance. */
export function backtestRequest(
  inputs: SizingStudyInputs,
  timeZone: string,
  draft: BacktestDraft,
  dateRange?: BacktestDateRange,
): { request: BacktestRequest | null; errors: string[] } {
  const errors: string[] = [];
  const powerKw = Number(draft.powerKw);
  const energyKwh = Number(draft.energyKwh);
  const days = Number(draft.days);
  if (!inputs.load) errors.push('The study has no load.');
  if (!inputs.tariff) errors.push('The EMS bills against a tariff: pick one in the study and save.');
  if (!(powerKw > 0) || !(energyKwh > 0)) errors.push('Give the battery’s power (kW) and energy (kWh).');
  if (!/^\d{4}-\d{2}-\d{2}$/.test(draft.startDate)) errors.push('Pick the first day to replay.');
  if (!Number.isInteger(days) || days < 1 || days > BACKTEST_MAX_DAYS) errors.push(`Replay 1 to ${BACKTEST_MAX_DAYS} days.`);
  else if (dateRange && /^\d{4}-\d{2}-\d{2}$/.test(draft.startDate)
    && (draft.startDate < dateRange.first || addDays(draft.startDate, days - 1) > dateRange.last)) {
    errors.push(`The study's data covers replays from ${dateRange.first} to ${dateRange.last} (the day before the first day is the forecast's warm-up).`);
  }
  if (errors.length > 0 || !inputs.load || !inputs.tariff) return { request: null, errors };

  const battery = inputs.battery;
  return {
    request: {
      load: inputs.load,
      pv: inputs.pv ?? null,
      timezone: timeZone,
      tariff: inputs.tariff,
      start: fromZonedInput(`${draft.startDate}T00:00`, timeZone),
      days,
      batteries: [{
        name: 'BESS',
        power_kw: powerKw,
        energy_kwh: energyKwh,
        round_trip_efficiency_pct: battery?.round_trip_efficiency_pct ?? BATTERY_DEFAULTS.round_trip_efficiency_pct,
        min_soc_pct: battery?.min_soc_pct ?? BATTERY_DEFAULTS.min_soc_pct,
        max_soc_pct: battery?.max_soc_pct ?? BATTERY_DEFAULTS.max_soc_pct,
      }],
      limits: {
        import_limit_kw: inputs.grid?.import_limit_kw ?? null,
        export_limit_kw: inputs.grid?.export_limit_kw ?? null,
      },
      horizon_hours: BACKTEST_HORIZON_HOURS,
      resolve_every_minutes: draft.resolveMinutes,
      degradation_cost_per_kwh: 0,
    },
    errors: [],
  };
}

export function runByName(response: BacktestResponse, name: BacktestRunName): BacktestRun {
  const run = response.runs.find(item => item.name === name);
  if (!run) throw new Error(`The backtest has no ${name} run`);
  return run;
}

/** The lines of the run's chart (keys of BacktestChartRow). */
export type BacktestChartKey = 'withoutBattery' | 'optimizer' | 'pv' | 'soc';

export const BACKTEST_CHART_KEYS: readonly BacktestChartKey[] = ['withoutBattery', 'optimizer', 'pv', 'soc'];

export const BACKTEST_CHART_LABELS: Record<BacktestChartKey, string> = {
  withoutBattery: 'Grid without battery',
  optimizer: 'Grid with the EMS',
  pv: 'PV',
  soc: 'SOC',
};

export interface BacktestChartRow {
  time: number; // epoch ms, for the axis
  load: number;
  pv: number;
  withoutBattery: number;
  optimizer: number;
  soc: number;
}

/** Every slot: the load and PV, the grid without a battery and with the optimizer, and its SOC. */
export function backtestChartRows(response: BacktestResponse): BacktestChartRow[] {
  const start = Date.parse(response.start);
  const slotMs = response.slot_minutes * 60 * 1000;
  const without = runByName(response, 'no_battery');
  const optimizer = runByName(response, 'lp_persistence');
  return response.load_kw.map((load, index) => ({
    time: start + index * slotMs,
    load,
    pv: response.pv_kw[index],
    withoutBattery: without.grid_kw[index],
    optimizer: optimizer.grid_kw[index],
    soc: optimizer.soc_pct[index],
  }));
}

export function replayedDays(response: BacktestResponse): number {
  return Math.round((response.slot_count * response.slot_minutes) / (24 * 60));
}

/** The headline: how much of perfect hindsight's savings the forecast-driven optimizer reaches. */
export function captureSummary(response: BacktestResponse): string {
  if (response.capture_pct === null) return 'No battery plan beats the site without one over these days.';
  return `The optimizer, re-planning on a day-ahead forecast, reaches ${response.capture_pct}% of perfect hindsight’s savings.`;
}
