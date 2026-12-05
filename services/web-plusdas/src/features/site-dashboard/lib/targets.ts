import type { DashboardTarget, PanelReduce, TargetRule, Threshold } from '@/api/types/siteDashboards';
import type { DevicePointsEntry } from '@/api/types/devices';
import type { DevicePoint } from '@/api/types/devicePoints';
import { DEVICE_FORECAST_VARIABLES, SITE_FORECAST_VARIABLES } from '@/api/types/forecast';
import { LOAD_FORECAST_VARIABLES } from '@/api/types/loadForecast';
import {
  bitSelectionId, forecastSelectionId, isStatusDataType, functionSelectionId, loadForecastSelectionId, parseForecastSelectionId,
  parseFunctionSelectionId, parseLoadForecastSelectionId, parseSelectionId, sortedBits,
} from '@/shared/lib/discretePoints';

// A panel's data are targets (as backend-ot stores them). The UI addresses each one by the same
// selection id the Historian and the asset tree use ("12", "12:bit3", "fn:3:name#1", "fc:site:x",
// "lf:site:x"), so the tree picks targets and the readings are fetched like the Historian's.

// What a panel's targets may be is its type's target rule (backend-ot's panel-types catalog): any
// series, a point, a measured point or a status point. backend-ot checks every save against it;
// these only decide what the asset tree offers.

/** Site functions and forecasts are offered only for a rule that takes any series. */
export const ruleTakesSeries = (rule: TargetRule): boolean => rule === 'series';

/** One bit of a bitfield is a target except where readings are aggregated (a bit has no magnitude). */
export const ruleTakesBits = (rule: TargetRule): boolean => rule !== 'measured_point';

/** Whether the asset tree lists the point for the rule: a status point is an enum, bool or bitfield;
 * a measured point is none of those and has stored readings (not a virtual point computed on read). */
export function pointFitsRule(rule: TargetRule, point: Pick<DevicePoint, 'data_type' | 'category' | 'profile_point_key'>): boolean {
  switch (rule) {
    case 'series':
    case 'point':
      return true;
    case 'status_point':
      return isStatusDataType(point.data_type);
    case 'measured_point':
      return !isStatusDataType(point.data_type) && !(point.category === 'VIRTUAL' && !point.profile_point_key);
  }
}

export function targetSelectionId(target: DashboardTarget): string {
  switch (target.kind) {
    case 'point':
      return target.bit == null ? String(target.point_id) : bitSelectionId(target.point_id, target.bit);
    case 'site_function':
      return functionSelectionId(target.function, target.device_id ?? undefined, target.series_index ?? 0);
    case 'pv_forecast':
      return forecastSelectionId(target.variable, target.device_id ?? undefined);
    case 'load_forecast':
      return loadForecastSelectionId(target.variable);
  }
}

/** The target a selection id stands for, keeping `previous`'s label and color when it is the
 * same selection; null for an id that is none of the known kinds. */
export function selectionTarget(selectionId: string, previous?: DashboardTarget): DashboardTarget | null {
  const style = previous && targetSelectionId(previous) === selectionId
    ? { label: previous.label ?? null, color: previous.color ?? null }
    : {};
  const loadForecast = parseLoadForecastSelectionId(selectionId);
  if (loadForecast) return { kind: 'load_forecast', variable: loadForecast.variable, ...style };
  const forecast = parseForecastSelectionId(selectionId);
  if (forecast) {
    return { kind: 'pv_forecast', variable: forecast.variable, device_id: forecast.deviceId ? Number(forecast.deviceId) : null, ...style };
  }
  const fn = parseFunctionSelectionId(selectionId);
  if (fn) {
    return {
      kind: 'site_function', function: fn.name, device_id: fn.deviceId ? Number(fn.deviceId) : null,
      series_index: fn.seriesIndex, ...style,
    };
  }
  const { pointId, bit } = parseSelectionId(selectionId);
  if (!/^\d+$/.test(pointId)) return null;
  return { kind: 'point', point_id: Number(pointId), bit: bit ?? null, ...style };
}

/** The targets for a new selection: kept ones keep their label and color, in the new order. */
export function targetsForSelection(selectionIds: string[], previous: DashboardTarget[]): DashboardTarget[] {
  const byId = new Map(previous.map(target => [targetSelectionId(target), target]));
  return selectionIds
    .map(selectionId => selectionTarget(selectionId, byId.get(selectionId)))
    .filter((target): target is DashboardTarget => target !== null);
}

export interface TargetInfo {
  /** The name to show: the target's own label, or one made from the site's catalog. */
  label: string;
  /** The same without the device (for a table with a device column). */
  shortLabel: string;
  unit: string | null;
  deviceName: string | null;
  /** False when the point or device is no longer on the site. */
  found: boolean;
}

/** What to call a target and its unit, from the site's devices and points. `formerDevices` (the
 * same with deleted devices and points) only names what was deleted, marked "(deleted)"; such a
 * target is never `found`. */
export function describeTarget(
  target: DashboardTarget, devices: DevicePointsEntry[], formerDevices: DevicePointsEntry[] = [],
): TargetInfo {
  const deviceName = (deviceId: number | null | undefined) =>
    deviceId == null ? null : devices.find(device => device.deviceId === deviceId)?.deviceName ?? null;
  const formerDeviceName = (deviceId: number | null | undefined) => {
    const name = deviceId == null ? null : formerDevices.find(device => device.deviceId === deviceId)?.deviceName;
    return name ? `${name} (deleted)` : null;
  };
  const named = (fallback: string, unit: string | null, device: string | null, found = true, short = fallback): TargetInfo =>
    ({ label: target.label || fallback, shortLabel: target.label || short, unit, deviceName: device, found });

  switch (target.kind) {
    case 'point': {
      for (const device of devices) {
        const point = device.points.find(candidate => candidate.id === target.point_id);
        if (!point) continue;
        if (target.bit == null) {
          return named(`${device.deviceName} · ${point.name}`, point.unit ?? null, device.deviceName, true, point.name);
        }
        const bitLabel = sortedBits(point.bitfield_detail).find(definition => definition.bit === target.bit)?.label ?? `bit ${target.bit}`;
        return named(`${device.deviceName} · ${point.name} · ${bitLabel}`, null, device.deviceName, true, `${point.name} · ${bitLabel}`);
      }
      for (const device of formerDevices) {
        const point = device.points.find(candidate => candidate.id === target.point_id);
        if (!point) continue;
        const bit = target.bit == null ? '' : ` · bit ${target.bit}`;
        const name = `${point.name}${bit} (deleted)`;
        return named(`${device.deviceName} · ${name}`, point.unit ?? null, device.deviceName, false, name);
      }
      return named(`Point ${target.point_id}`, null, null, false);
    }
    case 'site_function': {
      const device = deviceName(target.device_id) ?? formerDeviceName(target.device_id);
      const found = target.device_id == null || deviceName(target.device_id) !== null;
      const base = device ? `${device} · ${target.function}` : target.function;
      const index = target.series_index ?? 0;
      return named(index > 0 ? `${base} #${index}` : base, null, device, found);
    }
    case 'pv_forecast': {
      const device = deviceName(target.device_id) ?? formerDeviceName(target.device_id);
      const found = target.device_id == null || deviceName(target.device_id) !== null;
      const variables: Record<string, string> = target.device_id == null ? SITE_FORECAST_VARIABLES : DEVICE_FORECAST_VARIABLES;
      const variable = variables[target.variable] ?? target.variable;
      return named(device ? `Forecast · ${device} · ${variable}` : `Forecast · ${variable}`, null, device, found);
    }
    case 'load_forecast': {
      const variables: Record<string, string> = LOAD_FORECAST_VARIABLES;
      return named(`Forecast · ${variables[target.variable] ?? target.variable}`, null, null);
    }
  }
}

export interface Sample {
  time: number;
  value: number | null;
}

/** One number for a series over the time range: the newest value, or the min, max or mean of
 * the values (gap markers, null, are skipped). Null when there is no value. */
export function reduceSamples(samples: Sample[], reduce: PanelReduce): number | null {
  const values = samples.filter(sample => sample.value !== null && Number.isFinite(sample.value));
  if (values.length === 0) return null;
  switch (reduce) {
    case 'last':
      return values.reduce((newest, sample) => (sample.time >= newest.time ? sample : newest)).value;
    case 'min':
      return Math.min(...values.map(sample => sample.value as number));
    case 'max':
      return Math.max(...values.map(sample => sample.value as number));
    case 'avg':
      return values.reduce((sum, sample) => sum + (sample.value as number), 0) / values.length;
  }
}

/** The color of the highest threshold at or below `value` (thresholds are in increasing order);
 * null below the first one, or for no value. */
export function thresholdColor(value: number | null, thresholds: Threshold[] | undefined): string | null {
  if (value === null || !thresholds) return null;
  let color: string | null = null;
  for (const threshold of thresholds) {
    if (value >= threshold.value) color = threshold.color;
  }
  return color;
}

/** A number for a stat: `decimals` when given, otherwise fewer decimals as the number grows. */
export function formatValue(value: number | null, decimals?: number | null): string {
  if (value === null) return '—';
  if (decimals != null) return value.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  const magnitude = Math.abs(value);
  const automatic = magnitude >= 1000 ? 0 : magnitude >= 100 ? 1 : 2;
  return value.toLocaleString(undefined, { maximumFractionDigits: automatic });
}

/** Thresholds in increasing order of value without repeats (what backend-ot accepts); empty
 * values are dropped. */
export function normalizeThresholds(thresholds: Threshold[]): Threshold[] {
  const byValue = new Map<number, Threshold>();
  for (const threshold of thresholds) {
    if (Number.isFinite(threshold.value)) byValue.set(threshold.value, threshold);
  }
  return [...byValue.values()].sort((left, right) => left.value - right.value);
}
