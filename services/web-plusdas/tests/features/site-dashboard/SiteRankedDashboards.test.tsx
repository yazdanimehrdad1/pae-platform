// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { devicesApi } from '@/api/devices';
import { siteDashboardsApi } from '@/api/siteDashboards';
import type { SiteDashboardRecord } from '@/api/types/siteDashboards';
import SiteRankedDashboards from '@/features/site-dashboard/SiteRankedDashboards';

const dashboard = (id: number, name: string, rank: number | null): SiteDashboardRecord => ({
  id, site_id: 1001, name, description: '', position: id, rank, version: 1,
  created_at: '2026-12-01T00:00:00Z', updated_at: '2026-12-01T00:00:00Z', problems: [],
  definition: {
    schema_version: 1,
    time: { range: '6H', refresh_seconds: 0 },
    panels: [{ type: 'text', id: 'notes', title: `${name} notes`, grid: { x: 0, y: 0, w: 6, h: 4 }, body: 'Hello' }],
  },
});

function renderCard() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>
        <SiteRankedDashboards siteId="1001" siteTimeZone="America/Los_Angeles" />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const shownName = () => screen.getByRole('heading', { level: 4 }).textContent;

beforeEach(() => {
  vi.spyOn(devicesApi, 'getBySiteWithPoints').mockResolvedValue([]);
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe('SiteRankedDashboards', () => {
  it('starts at rank 1 and steps through the ranked dashboards with the arrows', async () => {
    vi.spyOn(siteDashboardsApi, 'list').mockResolvedValue([
      dashboard(1, 'Overview', 2), dashboard(2, 'Unranked', null), dashboard(3, 'Batteries', 1),
    ]);
    renderCard();

    expect(await screen.findByRole('heading', { name: 'Batteries' })).toBeTruthy();
    const previous = screen.getByRole('button', { name: 'Previous dashboard' }) as HTMLButtonElement;
    const next = screen.getByRole('button', { name: 'Next dashboard' }) as HTMLButtonElement;
    expect(previous.disabled).toBe(true);
    expect(screen.getByText('1 / 2')).toBeTruthy();
    expect(screen.getByRole('link', { name: /Open/ }).getAttribute('href')).toBe('/sites/1001?dashboard=3');

    fireEvent.click(next);
    expect(shownName()).toBe('Overview');
    expect(next.disabled).toBe(true);
    expect(screen.getByText('2 / 2')).toBeTruthy();
    expect(screen.getByRole('link', { name: /Open/ }).getAttribute('href')).toBe('/sites/1001?dashboard=1');

    fireEvent.click(previous);
    expect(shownName()).toBe('Batteries');
    expect(screen.queryByRole('heading', { name: 'Unranked' })).toBeNull();
  });

  it('names the dashboard each side arrow leads to, none at an end', async () => {
    vi.spyOn(siteDashboardsApi, 'list').mockResolvedValue([dashboard(1, 'A', 1), dashboard(2, 'B', 2), dashboard(3, 'C', 3)]);
    renderCard();

    const next = await screen.findByRole('button', { name: 'Next dashboard' });
    const previous = screen.getByRole('button', { name: 'Previous dashboard' });
    expect(next.getAttribute('title')).toBe('B');
    expect(next.textContent).toBe('B');
    expect(previous.getAttribute('title')).toBeNull();
    expect(previous.textContent).toBe('');

    fireEvent.click(next);
    expect(next.getAttribute('title')).toBe('C');
    expect(previous.getAttribute('title')).toBe('A');
    fireEvent.click(next);
    expect(next.getAttribute('title')).toBeNull();
  });

  it('jumps to a dashboard from its dot', async () => {
    vi.spyOn(siteDashboardsApi, 'list').mockResolvedValue([dashboard(1, 'A', 1), dashboard(2, 'B', 2), dashboard(3, 'C', 3)]);
    renderCard();

    fireEvent.click(await screen.findByRole('button', { name: 'Show C' }));
    expect(shownName()).toBe('C');
    expect(screen.getByText('3 / 3')).toBeTruthy();
  });

  it('steps with the arrow keys inside the card, stopping at the ends', async () => {
    vi.spyOn(siteDashboardsApi, 'list').mockResolvedValue([dashboard(1, 'A', 1), dashboard(2, 'B', 2)]);
    renderCard();

    const region = await screen.findByRole('region');
    fireEvent.keyDown(region, { key: 'ArrowRight' });
    expect(shownName()).toBe('B');
    fireEvent.keyDown(region, { key: 'ArrowRight' });
    expect(shownName()).toBe('B');
    fireEvent.keyDown(region, { key: 'ArrowLeft' });
    expect(shownName()).toBe('A');
    fireEvent.keyDown(region, { key: 'ArrowLeft' });
    expect(shownName()).toBe('A');
  });

  it('keeps focus in the card when an arrow reaches the end', async () => {
    vi.spyOn(siteDashboardsApi, 'list').mockResolvedValue([dashboard(1, 'A', 1), dashboard(2, 'B', 2)]);
    renderCard();

    const next = await screen.findByRole('button', { name: 'Next dashboard' });
    next.focus();
    fireEvent.click(next);
    expect(document.activeElement).toBe(screen.getByRole('region'));
  });

  it('steps on a sideways touch swipe, but not on a mouse drag or a mostly vertical swipe', async () => {
    vi.spyOn(siteDashboardsApi, 'list').mockResolvedValue([dashboard(1, 'A', 1), dashboard(2, 'B', 2)]);
    renderCard();

    const region = await screen.findByRole('region');
    const swipe = (pointerType: string, from: [number, number], to: [number, number]) => {
      fireEvent.pointerDown(region, { pointerType, clientX: from[0], clientY: from[1] });
      fireEvent.pointerUp(region, { pointerType, clientX: to[0], clientY: to[1] });
    };

    swipe('mouse', [300, 100], [100, 100]);
    expect(shownName()).toBe('A');
    swipe('touch', [300, 100], [250, 300]);
    expect(shownName()).toBe('A');
    swipe('touch', [300, 100], [100, 110]);
    expect(shownName()).toBe('B');
    swipe('touch', [100, 100], [300, 90]);
    expect(shownName()).toBe('A');
  });

  it('points to the dashboards when none is ranked', async () => {
    vi.spyOn(siteDashboardsApi, 'list').mockResolvedValue([dashboard(1, 'Overview', null)]);
    renderCard();

    expect(await screen.findByText('No ranked dashboards yet')).toBeTruthy();
    expect(screen.getByText(/rank up to 5 of them/)).toBeTruthy();
    expect(screen.getByRole('link', { name: /Open dashboards/ }).getAttribute('href')).toBe('/sites/1001');
  });

  it('suggests building one when the site has no dashboards', async () => {
    vi.spyOn(siteDashboardsApi, 'list').mockResolvedValue([]);
    renderCard();

    expect(await screen.findByText(/Build a dashboard for this site/)).toBeTruthy();
  });

  it('shows why the dashboards could not load', async () => {
    vi.spyOn(siteDashboardsApi, 'list').mockRejectedValue({ detail: { error: 'NotFoundError', message: 'Site 1001 not found' } });
    renderCard();

    expect(await screen.findByText(/Site 1001 not found/)).toBeTruthy();
  });
});
