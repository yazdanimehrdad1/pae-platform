// @vitest-environment jsdom
import type { ReactNode } from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { NotesSidebarProvider } from '@/shared/contexts/NotesSidebarContext';
import { useNotesSidebar } from '@/shared/hooks/useNotesSidebar';
import { useTrendsPanelLayout } from '@/features/historian/hooks/useTrendsPanelLayout';

const wrapper = ({ children }: { children: ReactNode }) => <NotesSidebarProvider>{children}</NotesSidebarProvider>;

/** The layout and the Notes column it shares the width with. */
function renderLayout() {
  return renderHook(() => ({ layout: useTrendsPanelLayout(), notes: useNotesSidebar() }), { wrapper });
}

/** A window of `width` px (jsdom has no matchMedia: without one the hook sees a laptop). */
function stubWidth(width: number) {
  vi.stubGlobal('matchMedia', (query: string) => {
    const minWidth = /min-width: (\d+)px/.exec(query);
    return {
      matches: minWidth ? width >= Number(minWidth[1]) : false,
      addEventListener: () => {}, removeEventListener: () => {},
    };
  });
}

beforeEach(() => localStorage.clear());

describe('useTrendsPanelLayout on a laptop', () => {
  it('gives way to the Notes column, and comes back when Notes closes', () => {
    // Notes start open (nothing stored): the panel closes for them.
    const { result } = renderLayout();
    expect(result.current.layout.isLaptop).toBe(true);
    expect(result.current.layout.isSidebarOpen).toBe(false);

    act(() => result.current.notes.setIsNotesCollapsed(true));
    expect(result.current.layout.isSidebarOpen).toBe(true);
  });

  it('opening the panel collapses Notes, and closing it brings Notes back', () => {
    const { result } = renderLayout();
    act(() => result.current.layout.togglePanel());
    expect(result.current.layout.isSidebarOpen).toBe(true);
    expect(result.current.notes.isNotesCollapsed).toBe(true);

    act(() => result.current.layout.togglePanel());
    expect(result.current.layout.isSidebarOpen).toBe(false);
    expect(result.current.notes.isNotesCollapsed).toBe(false);
  });

  it('toggles plainly while Notes stay collapsed, and widens', () => {
    localStorage.setItem('notes_panel_collapsed', 'true');
    const { result } = renderLayout();
    expect(result.current.layout.isSidebarOpen).toBe(true);
    act(() => result.current.layout.togglePanel());
    expect(result.current.layout.isSidebarOpen).toBe(false);
    act(() => result.current.layout.showPanel());
    expect(result.current.layout.isSidebarOpen).toBe(true);
    act(() => result.current.layout.toggleSidebarWide());
    expect(result.current.layout.isSidebarWide).toBe(true);
    expect(result.current.layout.isTrendsDrawerOpen).toBe(false);
  });
});

describe('useTrendsPanelLayout below laptop width', () => {
  it('uses a drawer and leaves Notes alone', () => {
    stubWidth(800);
    const { result } = renderLayout();
    expect(result.current.layout.isLaptop).toBe(false);

    act(() => result.current.layout.togglePanel());
    expect(result.current.layout.isTrendsDrawerOpen).toBe(true);
    act(() => result.current.layout.togglePanel());
    expect(result.current.layout.isTrendsDrawerOpen).toBe(false);
    act(() => result.current.layout.showPanel());
    expect(result.current.layout.isTrendsDrawerOpen).toBe(true);
    expect(result.current.notes.isNotesCollapsed).toBe(false);
  });
});
