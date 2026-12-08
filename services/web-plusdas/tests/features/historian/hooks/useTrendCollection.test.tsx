// @vitest-environment jsdom
import { useState } from 'react';
import { describe, expect, it, vi } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { toast } from '@/shared/hooks/useToast';
import type { Trend } from '@/features/historian/types';
import { useSavedTrends } from '@/features/historian/hooks/useSavedTrends';
import { MAX_TRENDS, useTrendCollection } from '@/features/historian/hooks/useTrendCollection';

vi.mock('@/shared/hooks/useToast', () => ({ toast: vi.fn() }));
vi.mock('@/features/historian/hooks/useSavedTrends', () => ({ useSavedTrends: vi.fn() }));

const trend = (id: string, points: string[] = []): Trend => ({ id, name: `T${id}`, points });

/** useSavedTrends as local state: `createTrend` adds the trend (or fails with `createError`). */
function renderCollection(initial: Trend[], { isLoaded = true, createError }: { isLoaded?: boolean; createError?: Error } = {}) {
  vi.mocked(useSavedTrends).mockImplementation(() => {
    const [trends, setTrends] = useState(initial);
    const createTrend = async (name: string) => {
      if (createError) throw createError;
      const created = { id: `new-${name}`, name, points: [] };
      setTrends(previous => [...previous, created]);
      return created;
    };
    return { trends, setTrends, createTrend, isLoaded };
  });
  return renderHook(() => useTrendCollection());
}

describe('useTrendCollection', () => {
  it('makes the first saved trend current once loaded', () => {
    const { result } = renderCollection([trend('1'), trend('2')]);
    expect(result.current.currentTrendId).toBe('1');
    expect(result.current.currentTrend?.name).toBe('T1');
  });

  it('has no current trend before the saved trends load', () => {
    const { result } = renderCollection([trend('1')], { isLoaded: false });
    expect(result.current.currentTrendId).toBe('');
    expect(result.current.currentTrend).toBeNull();
  });

  it('creates a trend with the trimmed name and makes it current', async () => {
    const { result } = renderCollection([trend('1')]);
    let created = false;
    await act(async () => { created = await result.current.addTrend('  Power  '); });
    expect(created).toBe(true);
    expect(result.current.currentTrendId).toBe('new-Power');
    expect(result.current.trends.map(candidate => candidate.name)).toEqual(['T1', 'Power']);
  });

  it.each([
    ['an empty name', '   ', 'Invalid Trend Name'],
    ['a name over 15 characters', 'x'.repeat(16), 'Trend Name Too Long'],
  ])('refuses %s', async (_, name, title) => {
    const { result } = renderCollection([trend('1')]);
    let created = true;
    await act(async () => { created = await result.current.addTrend(name); });
    expect(created).toBe(false);
    expect(toast).toHaveBeenCalledWith(expect.objectContaining({ title, variant: 'destructive' }));
    expect(result.current.trends).toHaveLength(1);
  });

  it(`refuses a trend past ${MAX_TRENDS}`, async () => {
    const { result } = renderCollection(Array.from({ length: MAX_TRENDS }, (_, index) => trend(String(index))));
    let created = true;
    await act(async () => { created = await result.current.addTrend('One more'); });
    expect(created).toBe(false);
    expect(toast).toHaveBeenCalledWith(expect.objectContaining({ title: 'Maximum Trends Reached' }));
  });

  it('keeps the current trend and says why when the server refuses a new one', async () => {
    const { result } = renderCollection([trend('1')], { createError: new Error('quota') });
    let created = true;
    await act(async () => { created = await result.current.addTrend('New'); });
    expect(created).toBe(false);
    expect(result.current.currentTrendId).toBe('1');
    expect(toast).toHaveBeenCalledWith(expect.objectContaining({ title: 'Trend Not Created', variant: 'destructive' }));
  });

  it('deleting the current trend makes the first remaining one current', () => {
    const { result } = renderCollection([trend('1'), trend('2'), trend('3')]);
    act(() => result.current.deleteTrend('1'));
    expect(result.current.trends.map(candidate => candidate.id)).toEqual(['2', '3']);
    expect(result.current.currentTrendId).toBe('2');
  });

  it('deleting another trend keeps the current one', () => {
    const { result } = renderCollection([trend('1'), trend('2')]);
    act(() => result.current.deleteTrend('2'));
    expect(result.current.currentTrendId).toBe('1');
  });

  it('renames a trend, and refuses an empty name', () => {
    const { result } = renderCollection([trend('1')]);
    let renamed = false;
    act(() => { renamed = result.current.renameTrend('1', ' Grid '); });
    expect(renamed).toBe(true);
    expect(result.current.trends[0].name).toBe('Grid');
    act(() => { renamed = result.current.renameTrend('1', ''); });
    expect(renamed).toBe(false);
    expect(result.current.trends[0].name).toBe('Grid');
  });

  it('moves a dragged trend to the target’s place, and ignores an unknown one', () => {
    const { result } = renderCollection([trend('1'), trend('2'), trend('3')]);
    act(() => result.current.moveTrend('3', '1'));
    expect(result.current.trends.map(candidate => candidate.id)).toEqual(['3', '1', '2']);
    act(() => result.current.moveTrend('9', '1'));
    expect(result.current.trends.map(candidate => candidate.id)).toEqual(['3', '1', '2']);
  });

  it("drops the styles of points removed from the current trend", () => {
    const { result } = renderCollection([{ ...trend('1', ['a', 'b']), styles: { a: { color: '#f00' }, b: { color: '#0f0' } } }]);
    act(() => result.current.setCurrentTrendPoints(['b']));
    expect(result.current.currentTrend?.points).toEqual(['b']);
    expect(result.current.stylesOf('1')).toEqual({ b: { color: '#0f0' } });
  });

  it('clears every trend’s points on a site switch', () => {
    const { result } = renderCollection([trend('1', ['a']), trend('2', ['b'])]);
    act(() => result.current.clearAllPoints());
    expect(result.current.trends.map(candidate => candidate.points)).toEqual([[], []]);
  });

  it('keeps a scale per trend, with the default for an unknown one', () => {
    const { result } = renderCollection([trend('1')]);
    const defaultScale = result.current.scaleOf('missing');
    act(() => result.current.setTrendScale('1', 'shared'));
    expect(result.current.scaleOf('1')).toBe('shared');
    expect(result.current.scaleOf('missing')).toBe(defaultScale);
  });
});
