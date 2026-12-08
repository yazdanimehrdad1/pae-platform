// @vitest-environment jsdom
import type { MouseEvent } from 'react';
import { describe, expect, it, vi } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { useDragZoom } from '@/features/historian/hooks/useDragZoom';

const MINUTE = 60_000;

/** A 100 px wide container at x = 10, where each pixel is one minute. */
function renderZoom() {
  const container = document.createElement('div');
  container.getBoundingClientRect = () => ({ left: 10, width: 100, height: 40 }) as DOMRect;
  const onZoom = vi.fn();
  const rendered = renderHook(() => useDragZoom({
    containerRef: { current: container },
    timestampAt: x => x * MINUTE,
    onZoom,
  }));
  return { ...rendered, onZoom };
}

const at = (clientX: number) => ({ clientX }) as MouseEvent<HTMLDivElement>;

describe('useDragZoom', () => {
  it('zooms to the dragged span, either direction, and highlights it while dragging', () => {
    const { result, onZoom } = renderZoom();
    act(() => result.current.handlers.onMouseDown(at(60)));
    act(() => result.current.handlers.onMouseMove(at(30)));
    expect(result.current.selectionRect).toEqual({ left: 20, width: 30, top: 0, height: 40 });

    act(() => result.current.handlers.onMouseUp());
    expect(onZoom).toHaveBeenCalledWith({ start: 20 * MINUTE, end: 50 * MINUTE });
    expect(result.current.selectionRect).toBeNull();
  });

  it('takes a drag of a minute or less as a click', () => {
    const { result, onZoom } = renderZoom();
    act(() => result.current.handlers.onMouseDown(at(30)));
    act(() => result.current.handlers.onMouseMove(at(31)));
    act(() => result.current.handlers.onMouseUp());
    expect(onZoom).not.toHaveBeenCalled();
  });

  it('ignores moves without a press, and a press without a move', () => {
    const { result, onZoom } = renderZoom();
    act(() => result.current.handlers.onMouseMove(at(50)));
    expect(result.current.selectionRect).toBeNull();
    act(() => result.current.handlers.onMouseDown(at(30)));
    act(() => result.current.handlers.onMouseLeave());
    expect(onZoom).not.toHaveBeenCalled();
  });
});
