// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import type { Trend } from '@/features/historian/types';
import { MAX_TRENDS } from '@/features/historian/hooks/useTrendCollection';
import { TrendTabsBar } from '@/features/historian/components/TrendTabsBar';

const TRENDS: Trend[] = [
  { id: '1', name: 'BESS', points: ['7'] },
  { id: '2', name: 'PV', points: [] },
];

function renderBar(trends: Trend[] = TRENDS, onOpenPanel?: () => void) {
  const handlers = {
    onSelectTrend: vi.fn(), onCurrentTrendChange: vi.fn(), onMoveTrend: vi.fn(), onClearTrend: vi.fn(),
    onRenameTrend: vi.fn(), onDeleteTrend: vi.fn(), onLayoutCountChange: vi.fn(), onNewTrend: vi.fn(),
  };
  render(<TrendTabsBar trends={trends} currentTrendId="1" layoutCount={1} onOpenPanel={onOpenPanel} {...handlers} />);
  return handlers;
}

/** The tab of the trend named `name` (the draggable box holding its buttons). */
const tabOf = (name: string) => screen.getByRole('button', { name }).parentElement as HTMLElement;
/** The tab's actions in order: clear, rename, delete. */
const actionsOf = (name: string) => Array.from(tabOf(name).querySelectorAll('button')).slice(1) as HTMLButtonElement[];

describe('TrendTabsBar', () => {
  it('selects, clears, renames and deletes from a tab', () => {
    const handlers = renderBar();
    fireEvent.click(screen.getByRole('button', { name: 'PV' }));
    expect(handlers.onSelectTrend).toHaveBeenCalledWith('2');

    const [clear, rename, remove] = actionsOf('BESS');
    fireEvent.click(clear);
    fireEvent.click(rename);
    fireEvent.click(remove);
    expect(handlers.onClearTrend).toHaveBeenCalledWith('1');
    expect(handlers.onRenameTrend).toHaveBeenCalledWith('1');
    expect(handlers.onDeleteTrend).toHaveBeenCalledWith('1');
    expect(handlers.onSelectTrend).toHaveBeenCalledTimes(1);
  });

  it('cannot clear a trend without points', () => {
    renderBar();
    expect(actionsOf('PV')[0].disabled).toBe(true);
  });

  it('moves a trend dropped on another, not on itself', () => {
    const handlers = renderBar();
    const dataTransfer = { effectAllowed: '', dropEffect: '' };
    fireEvent.dragStart(tabOf('PV'), { dataTransfer });
    fireEvent.drop(tabOf('PV'), { dataTransfer });
    expect(handlers.onMoveTrend).not.toHaveBeenCalled();
    fireEvent.drop(tabOf('BESS'), { dataTransfer });
    expect(handlers.onMoveTrend).toHaveBeenCalledWith('2', '1');
  });

  it('disables New Trend at the maximum, and shows the panel button only when given', () => {
    const full = Array.from({ length: MAX_TRENDS }, (_, index) => ({ id: String(index), name: `T${index}`, points: [] }));
    renderBar(full);
    expect((screen.getByRole('button', { name: 'New Trend' }) as HTMLButtonElement).disabled).toBe(true);
    expect(screen.queryByRole('button', { name: 'Trends Panel' })).toBeNull();
  });

  it('opens the Trends panel drawer below laptop width', () => {
    const onOpenPanel = vi.fn();
    const handlers = renderBar(TRENDS, onOpenPanel);
    fireEvent.click(screen.getByRole('button', { name: 'Trends Panel' }));
    expect(onOpenPanel).toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: 'New Trend' }));
    expect(handlers.onNewTrend).toHaveBeenCalled();
  });
});
