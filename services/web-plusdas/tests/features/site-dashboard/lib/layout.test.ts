import { describe, expect, it } from 'vitest';
import type { DashboardPanel, DashboardPanelType, PanelTypeSpec } from '@/api/types/siteDashboards';
import {
  applyLayout, bottomRow, duplicatePanel, GRID_COLUMNS, newPanel, newPanelId, panelIncomplete, problemsByPanel,
  readingOrder, toLayout,
} from '@/features/site-dashboard/lib/layout';

// Specs as backend-ot's panel-types catalog serves them (only what these tests use).
const SPECS: Partial<Record<DashboardPanelType, PanelTypeSpec>> = {
  timeseries: {
    type: 'timeseries', targets: { accepts: 'series', min_items: 1, max_items: 12 }, max_items: {},
    numbers: { y_min: { integer: false }, y_max: { integer: false } },
  },
  stat: {
    type: 'stat', targets: { accepts: 'series', min_items: 1, max_items: 6 }, max_items: { thresholds: 5 },
    numbers: { decimals: { integer: true, minimum: 0, maximum: 6 } },
  },
  gauge: {
    type: 'gauge', targets: { accepts: 'series', min_items: 1, max_items: 1 }, max_items: { thresholds: 5 },
    numbers: { min: { integer: false, default: 0 }, max: { integer: false, default: 100 }, decimals: { integer: true, minimum: 0, maximum: 6 } },
  },
  alarms: { type: 'alarms', targets: null, max_items: { device_ids: 100 }, numbers: {} },
  text: { type: 'text', targets: null, max_items: {}, numbers: {} },
  histogram: {
    type: 'histogram', targets: { accepts: 'measured_point', min_items: 1, max_items: 4 }, max_items: {},
    numbers: { bins: { integer: true, minimum: 5, maximum: 100, default: 20 }, min: { integer: false }, max: { integer: false } },
  },
  data_freshness: {
    type: 'data_freshness', targets: null, max_items: { device_ids: 100 },
    numbers: { stale_after_seconds: { integer: true, minimum: 10, maximum: 86400, default: 60 } },
  },
};
const spec = (type: DashboardPanelType): PanelTypeSpec => SPECS[type] as PanelTypeSpec;
const POINT = { kind: 'point' as const, point_id: 1 };

const text = (id: string, x: number, y: number, w = 6, h = 4): DashboardPanel =>
  ({ type: 'text', id, title: id, grid: { x, y, w, h }, body: '' });

describe('placing panels', () => {
  const panels = [text('a', 0, 0), text('b', 6, 0, 6, 9), text('c', 0, 4)];

  it('puts a new panel under every other one, with an unused id', () => {
    expect(bottomRow(panels)).toBe(9);
    const panel = newPanel(spec('timeseries'), panels);
    expect(panel).toMatchObject({ type: 'timeseries', id: 'timeseries-1', targets: [] });
    expect(panel.grid.y).toBe(9);
    expect(panel.grid.x + panel.grid.w).toBeLessThanOrEqual(GRID_COLUMNS);
  });

  it("starts numeric options at the spec's defaults", () => {
    expect(newPanel(spec('histogram'), [])).toMatchObject({ type: 'histogram', targets: [], bins: 20, min: null, max: null });
    expect(newPanel(spec('gauge'), [])).toMatchObject({ min: 0, max: 100 });
    expect(newPanel(spec('data_freshness'), [])).toMatchObject({ device_ids: [], stale_after_seconds: 60 });
  });

  it('numbers ids past the ones taken', () => {
    expect(newPanelId([text('latest-table-1', 0, 0)], 'latest_table')).toBe('latest-table-2');
  });

  it('duplicates a panel under the others with a new id', () => {
    const copy = duplicatePanel(panels[0], panels);
    expect(copy).toMatchObject({ type: 'text', id: 'text-1', grid: { x: 0, y: 9, w: 6, h: 4 } });
  });

  it('stacks panels in reading order on a phone', () => {
    expect(readingOrder(panels).map(panel => panel.id)).toEqual(['a', 'b', 'c']);
    expect(readingOrder([text('low', 0, 5), text('right', 8, 0), text('left', 0, 0)]).map(panel => panel.id)).toEqual(['left', 'right', 'low']);
  });
});

describe('grid layout', () => {
  const panels = [text('a', 0, 0), text('b', 6, 0)];

  it('gives the grid every panel with its minimum size', () => {
    expect(toLayout(panels)[0]).toEqual({ i: 'a', x: 0, y: 0, w: 6, h: 4, minW: 2, minH: 2 });
  });

  it('writes moved positions back, by panel id', () => {
    const moved = applyLayout(panels, [{ i: 'a', x: 0, y: 4, w: 12, h: 4 }, { i: 'b', x: 6, y: 0, w: 6, h: 4 }]);
    expect(moved[0].grid).toEqual({ x: 0, y: 4, w: 12, h: 4 });
    expect(moved[1]).toBe(panels[1]);
  });

  it('returns the same panels when nothing moved', () => {
    expect(applyLayout(panels, toLayout(panels))).toBe(panels);
  });
});

describe('panelIncomplete', () => {
  it('asks for data on a panel that needs it', () => {
    expect(panelIncomplete(newPanel(spec('stat'), []), spec('stat'))).toBe('Pick at least one series');
    expect(panelIncomplete(newPanel(spec('histogram'), []), spec('histogram'))).toBe('Pick at least one point');
    expect(panelIncomplete(newPanel(spec('alarms'), []), spec('alarms'))).toBeNull();
    expect(panelIncomplete(newPanel(spec('text'), []), spec('text'))).toBeNull();
  });

  it('refuses inverted ranges', () => {
    const gauge = { ...newPanel(spec('gauge'), []), targets: [POINT], min: 10, max: 10 } as DashboardPanel;
    expect(panelIncomplete(gauge, spec('gauge'))).toBe('Min must be below max');
    const chart = { ...newPanel(spec('timeseries'), []), targets: [POINT], y_min: 5, y_max: 1 } as DashboardPanel;
    expect(panelIncomplete(chart, spec('timeseries'))).toBe('Axis min must be below axis max');
    const histogram = { ...newPanel(spec('histogram'), []), targets: [POINT], min: 5 } as DashboardPanel;
    expect(panelIncomplete(histogram, spec('histogram'))).toBeNull();
  });

  it("keeps numbers within the spec's bounds", () => {
    const histogram = (bins: number) => ({ ...newPanel(spec('histogram'), []), targets: [POINT], bins }) as DashboardPanel;
    expect(panelIncomplete(histogram(4), spec('histogram'))).toBe('Buckets must be from 5 to 100');
    expect(panelIncomplete(histogram(101), spec('histogram'))).toBe('Buckets must be from 5 to 100');
    expect(panelIncomplete(histogram(7.5), spec('histogram'))).toBe('Buckets must be a whole number');
    expect(panelIncomplete(histogram(100), spec('histogram'))).toBeNull();
  });

  it('checks nothing before the spec has loaded', () => {
    expect(panelIncomplete(newPanel(spec('stat'), []), undefined)).toBeNull();
  });
});

describe('problemsByPanel', () => {
  it('groups backend-ot\'s problems by panel id', () => {
    const byPanel = problemsByPanel(['power: point 9 is not on this site', 'power: point 8 is not on this site', 'odd problem']);
    expect(byPanel.get('power')).toEqual(['point 9 is not on this site', 'point 8 is not on this site']);
    expect(byPanel.get('')).toEqual(['odd problem']);
  });
});
