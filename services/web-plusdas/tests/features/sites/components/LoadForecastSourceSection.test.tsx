// @vitest-environment jsdom
import type { ReactNode } from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { devicesApi } from '@/api/devices';
import { loadForecastApi } from '@/api/loadForecast';
import type { DevicePointsEntry } from '@/api/types/devices';
import type { DevicePoint } from '@/api/types/devicePoints';
import { LoadForecastSourceSection } from '@/features/sites/components/LoadForecastSourceSection';

vi.mock('@/shared/hooks/use-toast', () => ({ toast: vi.fn() }));

const point = (id: number, name: string, unit: string) => ({ id, name, unit, data_type: 'float32' } as DevicePoint);
const meter: DevicePointsEntry = {
  deviceId: 41, deviceName: 'Site load', deviceType: 'IED',
  groups: { standardized: [point(1, 'IED_ACTIVE_POWER', 'kW')], native: [point(410, 'W', 'W')], virtual: [point(420, 'Load', 'kW')] },
  points: [],
};
const SOURCE = { site_id: 1001, device_id: 41, point_id: 410, updated_by: '7', updated_at: '2026-10-21T11:00:00Z' };

function renderSection() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const wrapper = ({ children }: { children: ReactNode }) => <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  render(<LoadForecastSourceSection siteId="1001" />, { wrapper });
}

beforeEach(() => {
  vi.restoreAllMocks();
  vi.spyOn(devicesApi, 'getBySiteWithPoints').mockResolvedValue([meter]);
});

describe('LoadForecastSourceSection', () => {
  it('shows the chosen source; Save waits for a change and Clear deletes it', async () => {
    vi.spyOn(loadForecastApi, 'getSource').mockResolvedValue(SOURCE);
    const deleteSource = vi.spyOn(loadForecastApi, 'deleteSource').mockResolvedValue(undefined);
    renderSection();

    await waitFor(() => expect(screen.getByText('W (W)')).toBeTruthy());
    expect((screen.getByText('Save source').closest('button') as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByText('Clear'));
    await waitFor(() => expect(deleteSource).toHaveBeenCalledWith('1001'));
  });

  it('has nothing to clear without a source', async () => {
    vi.spyOn(loadForecastApi, 'getSource').mockRejectedValue({ detail: 'site 1001 has no load forecast source' });
    renderSection();
    await waitFor(() => expect(devicesApi.getBySiteWithPoints).toHaveBeenCalled());
    expect((screen.getByText('Clear').closest('button') as HTMLButtonElement).disabled).toBe(true);
    expect((screen.getByText('Save source').closest('button') as HTMLButtonElement).disabled).toBe(true);
  });
});
