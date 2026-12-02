import type {
  DashboardDefinition, DashboardPanel, DashboardPanelType, GridPosition,
} from '@/api/types/siteDashboards';

// Panels sit on a grid of GRID_COLUMNS columns (backend-ot's GRID_COLUMNS) and rows of
// ROW_HEIGHT pixels. react-grid-layout moves and resizes them; the layout it reports is written
// back into each panel's `grid`.

export const GRID_COLUMNS = 24;
export const ROW_HEIGHT = 30;
export const MAX_PANELS = 50;

export const PANEL_TYPE_LABELS: Record<DashboardPanelType, string> = {
  timeseries: 'Time series',
  stat: 'Stat',
  gauge: 'Gauge',
  latest_table: 'Latest values',
  alarms: 'Alarms',
  text: 'Text',
};

export const PANEL_TYPE_DESCRIPTIONS: Record<DashboardPanelType, string> = {
  timeseries: 'Points, site functions and forecasts over time',
  stat: 'A big number per series: latest, min, max or average',
  gauge: 'One value on a dial between a min and a max',
  latest_table: 'The newest reading of each point, with its time',
  alarms: 'Active alarms of the site, and recently cleared ones',
  text: 'Notes, instructions and links (Markdown)',
};

// The size a new panel of each type starts with (columns x rows).
const DEFAULT_SIZE: Record<DashboardPanelType, { w: number; h: number }> = {
  timeseries: { w: 12, h: 9 },
  stat: { w: 6, h: 5 },
  gauge: { w: 6, h: 7 },
  latest_table: { w: 12, h: 9 },
  alarms: { w: 12, h: 9 },
  text: { w: 8, h: 5 },
};

// The smallest a panel of each type may be resized to.
export const MIN_SIZE: Record<DashboardPanelType, { w: number; h: number }> = {
  timeseries: { w: 4, h: 5 },
  stat: { w: 2, h: 3 },
  gauge: { w: 3, h: 5 },
  latest_table: { w: 4, h: 4 },
  alarms: { w: 4, h: 4 },
  text: { w: 2, h: 2 },
};

export function emptyDefinition(): DashboardDefinition {
  return { schema_version: 1, time: { range: '1D', refresh_seconds: 60 }, panels: [] };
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

/** A new panel of `type`, placed under the others, with its default options and no data yet
 * (the editor asks for targets before it can be saved, for the types that need them). */
export function newPanel(type: DashboardPanelType, panels: DashboardPanel[]): DashboardPanel {
  const id = newPanelId(panels, type);
  const grid: GridPosition = { x: 0, y: bottomRow(panels), ...DEFAULT_SIZE[type] };
  const title = PANEL_TYPE_LABELS[type];
  switch (type) {
    case 'timeseries':
      return { type, id, title, grid, targets: [], style: 'line', y_min: null, y_max: null, show_legend: true };
    case 'stat':
      return { type, id, title, grid, targets: [], reduce: 'last', decimals: null, unit: null, thresholds: [], show_sparkline: true };
    case 'gauge':
      return { type, id, title, grid, targets: [], reduce: 'last', min: 0, max: 100, decimals: null, unit: null, thresholds: [] };
    case 'latest_table':
      return { type, id, title, grid, targets: [], show_device: true, show_time: true };
    case 'alarms':
      return { type, id, title, grid, severity: null, device_ids: [], show_recent: true };
    case 'text':
      return { type, id, title: '', grid, body: '' };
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

/** Max targets a panel type takes (backend-ot's limits); 0 for types without targets. */
export function maxTargets(type: DashboardPanelType): number {
  switch (type) {
    case 'timeseries': return 12;
    case 'stat': return 6;
    case 'gauge': return 1;
    case 'latest_table': return 30;
    default: return 0;
  }
}

export function panelTargets(panel: DashboardPanel) {
  return 'targets' in panel ? panel.targets : [];
}

/** Why the panel can't be saved yet (null when it can). */
export function panelIncomplete(panel: DashboardPanel): string | null {
  if (maxTargets(panel.type) > 0 && panelTargets(panel).length === 0) return 'Pick at least one series';
  if (panel.type === 'timeseries' && panel.y_min != null && panel.y_max != null && panel.y_min >= panel.y_max) {
    return 'Axis min must be below axis max';
  }
  if (panel.type === 'gauge' && (panel.min ?? 0) >= (panel.max ?? 100)) return 'Min must be below max';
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
