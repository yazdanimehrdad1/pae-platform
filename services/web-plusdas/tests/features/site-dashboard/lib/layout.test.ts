import { describe, expect, it } from 'vitest';
import type { DashboardPanel } from '@/api/types/siteDashboards';
import {
  applyLayout, bottomRow, duplicatePanel, GRID_COLUMNS, newPanel, newPanelId, panelIncomplete, problemsByPanel,
  readingOrder, toLayout,
} from '@/features/site-dashboard/lib/layout';

const text = (id: string, x: number, y: number, w = 6, h = 4): DashboardPanel =>
  ({ type: 'text', id, title: id, grid: { x, y, w, h }, body: '' });

describe('placing panels', () => {
  const panels = [text('a', 0, 0), text('b', 6, 0, 6, 9), text('c', 0, 4)];

  it('puts a new panel under every other one, with an unused id', () => {
    expect(bottomRow(panels)).toBe(9);
    const panel = newPanel('timeseries', panels);
    expect(panel).toMatchObject({ type: 'timeseries', id: 'timeseries-1', targets: [] });
    expect(panel.grid.y).toBe(9);
    expect(panel.grid.x + panel.grid.w).toBeLessThanOrEqual(GRID_COLUMNS);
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
    expect(panelIncomplete(newPanel('stat', []))).toBe('Pick at least one series');
    expect(panelIncomplete(newPanel('alarms', []))).toBeNull();
    expect(panelIncomplete(newPanel('text', []))).toBeNull();
  });

  it('refuses inverted ranges', () => {
    const gauge = { ...newPanel('gauge', []), targets: [{ kind: 'point' as const, point_id: 1 }], min: 10, max: 10 };
    expect(panelIncomplete(gauge as DashboardPanel)).toBe('Min must be below max');
  });
});

describe('problemsByPanel', () => {
  it('groups backend-ot\'s problems by panel id', () => {
    const byPanel = problemsByPanel(['power: point 9 is not on this site', 'power: point 8 is not on this site', 'odd problem']);
    expect(byPanel.get('power')).toEqual(['point 9 is not on this site', 'point 8 is not on this site']);
    expect(byPanel.get('')).toEqual(['odd problem']);
  });
});
