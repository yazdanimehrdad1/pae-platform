import type {
  DashboardDefinition, DashboardPanel, DashboardPanelType, GridPosition, PanelTypeSpec,
} from '@/api/types/siteDashboards';
import { DEFAULT_REFRESH_SECONDS, DEFAULT_VIEW_RANGE } from '../context';

// Panels sit on a grid of GRID_COLUMNS columns (backend-ot's GRID_COLUMNS) and rows of
// ROW_HEIGHT pixels. react-grid-layout moves and resizes them; the layout it reports is written
// back into each panel's `grid`.

export const GRID_COLUMNS = 24;
export const ROW_HEIGHT = 30;
export const MAX_PANELS = 50;

/** A definition's panels; backend-ot always sends the list (the contract marks it optional because it
 * has a default). */
export const panelsOf = (definition: DashboardDefinition): DashboardPanel[] => definition.panels ?? [];

export const PANEL_TYPE_LABELS: Record<DashboardPanelType, string> = {
  timeseries: 'Time series',
  stat: 'Stat',
  gauge: 'Gauge',
  latest_table: 'Latest values',
  alarms: 'Alarms',
  text: 'Text',
  heatmap: 'Heatmap',
  bar_gauge: 'Bar gauge',
  state_timeline: 'State timeline',
  table: 'Table',
  histogram: 'Histogram',
  data_freshness: 'Data freshness',
};

export const PANEL_TYPE_DESCRIPTIONS: Record<DashboardPanelType, string> = {
  timeseries: 'Points, site functions and forecasts over time',
  stat: 'A big number per series: latest, min, max or average',
  gauge: 'One value on a dial between a min and a max',
  latest_table: 'The newest reading of each point, with its time',
  alarms: 'Active alarms of the site, and recently cleared ones',
  text: 'Notes, instructions and links (Markdown)',
  heatmap: 'Hourly average of a measured point, by day and hour of day',
  bar_gauge: 'Each series as a bar between a min and a max',
  state_timeline: 'Status points as colored bands of their states over time',
  table: 'Every reading of its points over the time range, with a CSV download',
  histogram: "How often measured points' readings fall in each range of values",
  data_freshness: 'When each device was last read, stale ones marked',
};

// The size a new panel of each type starts with (columns x rows).
const DEFAULT_SIZE: Record<DashboardPanelType, { w: number; h: number }> = {
  timeseries: { w: 12, h: 9 },
  stat: { w: 6, h: 5 },
  gauge: { w: 6, h: 7 },
  latest_table: { w: 12, h: 9 },
  alarms: { w: 12, h: 9 },
  text: { w: 8, h: 5 },
  heatmap: { w: 12, h: 9 },
  bar_gauge: { w: 12, h: 7 },
  state_timeline: { w: 12, h: 7 },
  table: { w: 12, h: 9 },
  histogram: { w: 12, h: 8 },
  data_freshness: { w: 8, h: 7 },
};

// The smallest a panel of each type may be resized to.
export const MIN_SIZE: Record<DashboardPanelType, { w: number; h: number }> = {
  timeseries: { w: 4, h: 5 },
  stat: { w: 2, h: 3 },
  gauge: { w: 3, h: 5 },
  latest_table: { w: 4, h: 4 },
  alarms: { w: 4, h: 4 },
  text: { w: 2, h: 2 },
  heatmap: { w: 6, h: 5 },
  bar_gauge: { w: 4, h: 3 },
  state_timeline: { w: 6, h: 3 },
  table: { w: 6, h: 4 },
  histogram: { w: 4, h: 5 },
  data_freshness: { w: 4, h: 4 },
};

// Whether a type's targets get their own color (lines, numbers, bars); tables, a heatmap's one point
// and a state timeline's lanes (colored by state) don't.
export const TARGET_COLORS: Record<DashboardPanelType, boolean> = {
  timeseries: true, stat: true, gauge: true, latest_table: false, alarms: false, text: false,
  heatmap: false, bar_gauge: true, state_timeline: false, table: false, histogram: true, data_freshness: false,
};

// What the editor calls each numeric option (backend-ot's field names, from the panel-types catalog).
export const NUMBER_LABELS: Record<string, string> = {
  y_min: 'Axis min', y_max: 'Axis max', min: 'Min', max: 'Max', decimals: 'Decimals', bins: 'Buckets',
  color_min: 'Color min', color_max: 'Color max', stale_after_seconds: 'Stale after (seconds)', max_rows: 'Rows per point',
};

export const numberLabel = (field: string): string => NUMBER_LABELS[field] ?? field;

// Numeric options that are a lower and an upper value: the first must be below the second.
const RANGE_PAIRS: [string, string][] = [['y_min', 'y_max'], ['min', 'max'], ['color_min', 'color_max']];

/** The defaults of a type's numeric options, as backend-ot's panel model has them. */
function numberDefaults(spec: PanelTypeSpec): Record<string, number> {
  return Object.fromEntries(
    Object.entries(spec.numbers ?? {}).flatMap(([field, number]) => (number.default != null ? [[field, number.default] as const] : [])),
  );
}

export function emptyDefinition(): DashboardDefinition {
  return { schema_version: 1, time: { range: DEFAULT_VIEW_RANGE, refresh_seconds: DEFAULT_REFRESH_SECONDS }, panels: [] };
}

/** The first row below every panel. */
export function bottomRow(panels: DashboardPanel[]): number {
  return panels.reduce((bottom, panel) => Math.max(bottom, panel.grid.y + panel.grid.h), 0);
}

/** An id no other panel of the dashboard has: "<type>-<n>". */
export function newPanelId(panels: DashboardPanel[], type: DashboardPanelType): string {
  const taken = new Set(panels.map(panel => panel.id));
  const prefix = type.replace('_', '-');
  let index = 1;
  while (taken.has(`${prefix}-${index}`)) index += 1;
  return `${prefix}-${index}`;
}

/** A new panel of `spec`'s type, placed under the others, with its default options (numbers from
 * the spec) and no data yet (the editor asks for targets before it can be saved, for the types that
 * need them). */
export function newPanel(spec: PanelTypeSpec, panels: DashboardPanel[]): DashboardPanel {
  return { ...basePanel(spec.type, panels), ...numberDefaults(spec) } as DashboardPanel;
}

// A panel of each type before the numeric options its spec gives defaults to (min, max, bins, ...).
type PanelBeforeNumbers = {
  [Type in DashboardPanelType]: Partial<Extract<DashboardPanel, { type: Type }>> & { type: Type };
}[DashboardPanelType];

function basePanel(type: DashboardPanelType, panels: DashboardPanel[]): PanelBeforeNumbers {
  const id = newPanelId(panels, type);
  const grid: GridPosition = { x: 0, y: bottomRow(panels), ...DEFAULT_SIZE[type] };
  const title = PANEL_TYPE_LABELS[type];
  switch (type) {
    case 'timeseries':
      return { type, id, title, grid, targets: [], style: 'line', y_min: null, y_max: null, show_legend: true };
    case 'stat':
      return { type, id, title, grid, targets: [], reduce: 'last', decimals: null, unit: null, thresholds: [], show_sparkline: true };
    case 'gauge':
      return { type, id, title, grid, targets: [], reduce: 'last', decimals: null, unit: null, thresholds: [] };
    case 'latest_table':
      return { type, id, title, grid, targets: [], show_device: true, show_time: true };
    case 'alarms':
      return { type, id, title, grid, severity: null, device_ids: [], show_recent: true };
    case 'text':
      return { type, id, title: '', grid, body: '' };
    case 'heatmap':
      return { type, id, title, grid, targets: [], decimals: null, unit: null, color_min: null, color_max: null };
    case 'bar_gauge':
      return { type, id, title, grid, targets: [], reduce: 'last', orientation: 'horizontal', decimals: null, unit: null, thresholds: [] };
    case 'state_timeline':
      return { type, id, title, grid, targets: [], show_legend: true };
    case 'table':
      return { type, id, title, grid, targets: [], newest_first: true };
    case 'histogram':
      return { type, id, title, grid, targets: [], min: null, max: null, decimals: null, unit: null };
    case 'data_freshness':
      return { type, id, title, grid, device_ids: [] };
  }
}

/** A copy of `panel` with a new id, placed under the others. */
export function duplicatePanel(panel: DashboardPanel, panels: DashboardPanel[]): DashboardPanel {
  return {
    ...structuredClone(panel),
    id: newPanelId(panels, panel.type),
    grid: { ...panel.grid, x: 0, y: bottomRow(panels) },
  };
}

export function panelTargets(panel: DashboardPanel) {
  return 'targets' in panel ? panel.targets : [];
}

/** Why the panel can't be saved yet (null when it can), by its type's spec: too few targets, a
 * number out of its bounds, or a lower value not below its upper one. */
export function panelIncomplete(panel: DashboardPanel, spec: PanelTypeSpec | undefined): string | null {
  if (!spec) return null;
  const targets = spec.targets;
  if (targets && panelTargets(panel).length < targets.min_items) {
    return targets.accepts === 'series' ? 'Pick at least one series' : 'Pick at least one point';
  }
  const values = panel as unknown as Record<string, unknown>;
  const valueOf = (field: string): number | null => {
    const value = values[field] ?? spec.numbers?.[field]?.default;
    return typeof value === 'number' && Number.isFinite(value) ? value : null;
  };
  for (const [field, number] of Object.entries(spec.numbers ?? {})) {
    const value = valueOf(field);
    if (value === null) continue;
    if (number.integer && !Number.isInteger(value)) return `${numberLabel(field)} must be a whole number`;
    if ((number.minimum != null && value < number.minimum) || (number.maximum != null && value > number.maximum)) {
      return `${numberLabel(field)} must be from ${number.minimum ?? '−∞'} to ${number.maximum ?? '∞'}`;
    }
  }
  for (const [low, high] of RANGE_PAIRS) {
    if (!(low in (spec.numbers ?? {})) || !(high in (spec.numbers ?? {}))) continue;
    const lowValue = valueOf(low);
    const highValue = valueOf(high);
    if (lowValue !== null && highValue !== null && lowValue >= highValue) {
      return `${numberLabel(low)} must be below ${numberLabel(high).toLowerCase()}`;
    }
  }
  return null;
}

export interface LayoutCell {
  i: string;
  x: number;
  y: number;
  w: number;
  h: number;
  minW: number;
  minH: number;
}

export function toLayout(panels: DashboardPanel[]): LayoutCell[] {
  return panels.map(panel => ({
    i: panel.id, ...panel.grid, minW: MIN_SIZE[panel.type].w, minH: MIN_SIZE[panel.type].h,
  }));
}

/** The panels with the positions of `layout` (by panel id); unchanged objects for unmoved panels,
 * so a layout report that moved nothing returns the same array. */
export function applyLayout(panels: DashboardPanel[], layout: readonly Pick<LayoutCell, 'i' | 'x' | 'y' | 'w' | 'h'>[]): DashboardPanel[] {
  const cells = new Map(layout.map(cell => [cell.i, cell]));
  let changed = false;
  const next = panels.map(panel => {
    const cell = cells.get(panel.id);
    if (!cell) return panel;
    const { x, y, w, h } = cell;
    if (panel.grid.x === x && panel.grid.y === y && panel.grid.w === w && panel.grid.h === h) return panel;
    changed = true;
    return { ...panel, grid: { x, y, w, h } };
  });
  return changed ? next : panels;
}

/** Reading order (top to bottom, then left to right): how a phone stacks the panels. */
export function readingOrder(panels: DashboardPanel[]): DashboardPanel[] {
  return [...panels].sort((left, right) => left.grid.y - right.grid.y || left.grid.x - right.grid.x);
}

/** backend-ot's problems ("<panel id>: <problem>") by panel id; those of no panel under "". */
export function problemsByPanel(problems: string[] | undefined): Map<string, string[]> {
  const byPanel = new Map<string, string[]>();
  for (const problem of problems ?? []) {
    const separator = problem.indexOf(': ');
    const [panelId, text] = separator > 0 ? [problem.slice(0, separator), problem.slice(separator + 2)] : ['', problem];
    byPanel.set(panelId, [...(byPanel.get(panelId) ?? []), text]);
  }
  return byPanel;
}
