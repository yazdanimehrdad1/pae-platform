// @vitest-environment jsdom
import type { ReactNode } from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { sitesApi } from '@/api';
import type { Site } from '@/api/types/sites';
import { useHistorianSite } from '@/features/historian/hooks/useHistorianSite';

const SITES = [{ id: '1001', name: 'Alpha' }, { id: '1002', name: 'Beta' }] as Site[];

function renderSite(sites: Site[], routeState?: unknown) {
  vi.spyOn(sitesApi, 'getAll').mockResolvedValue(sites);
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[{ pathname: '/historian', state: routeState }]}>{children}</MemoryRouter>
    </QueryClientProvider>
  );
  const onSiteSwitch = vi.fn();
  return { ...renderHook(() => useHistorianSite(onSiteSwitch), { wrapper }), onSiteSwitch };
}

afterEach(() => vi.restoreAllMocks());

describe('useHistorianSite', () => {
  it('shows the first site by default', async () => {
    const { result, onSiteSwitch } = renderSite(SITES);
    await waitFor(() => expect(result.current.selectedSiteId).toBe('1001'));
    expect(result.current.selectedSite?.name).toBe('Alpha');
    expect(onSiteSwitch).not.toHaveBeenCalled();
  });

  it('shows the site the Devices page passed in', async () => {
    const { result } = renderSite(SITES, { selectedSite: { id: '1002' } });
    await waitFor(() => expect(result.current.selectedSiteId).toBe('1002'));
  });

  it('falls back to the first site when the passed-in one is unknown', async () => {
    const { result } = renderSite(SITES, { selectedSite: { id: '9999' } });
    await waitFor(() => expect(result.current.selectedSiteId).toBe('1001'));
  });

  it('selects nothing when there are no sites', async () => {
    const { result } = renderSite([]);
    await waitFor(() => expect(sitesApi.getAll).toHaveBeenCalled());
    expect(result.current.selectedSiteId).toBe('');
    expect(result.current.selectedSite).toBeUndefined();
  });

  it('reports a switch to another site, not the first pick or the same site', async () => {
    const { result, onSiteSwitch } = renderSite(SITES);
    await waitFor(() => expect(result.current.selectedSiteId).toBe('1001'));
    act(() => result.current.setSelectedSiteId('1001'));
    expect(onSiteSwitch).not.toHaveBeenCalled();
    act(() => result.current.setSelectedSiteId('1002'));
    expect(onSiteSwitch).toHaveBeenCalledTimes(1);
  });
});
