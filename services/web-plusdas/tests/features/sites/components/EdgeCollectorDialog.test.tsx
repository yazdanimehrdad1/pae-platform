// @vitest-environment jsdom
import type { ReactNode } from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { edgeCollectorsApi } from '@/api/edgeCollectors';
import type { EdgeCollector, EdgePollPlan } from '@/api/types/edgeCollectors';
import type { SiteRecord } from '@/api/types/sites';
import { EdgeCollectorDialog } from '@/features/sites/components/EdgeCollectorDialog';

vi.mock('@/shared/hooks/useToast', () => ({ toast: vi.fn() }));

const SITE: SiteRecord = {
  site_id: 1001, client_id: 'alpha-corp', name: 'Alpha Solar Farm', operator: 'PAE', capacity: '5 MW', device_count: 3,
  description: null, profile: null, timezone: 'UTC', acquisition_mode: 'edge',
  created_at: '2026-09-24T00:00:00Z', updated_at: '2026-09-25T00:00:00Z', last_update: '2026-09-25T00:00:00Z',
};
const COLLECTOR: EdgeCollector = {
  site_id: 1001, name: 'box-001', token_prefix: 'pae_edge_abcd', aggregator_host: '192.168.1.10', aggregator_port: 502,
  last_seen_at: null, software_version: null, last_fingerprint: null, current_fingerprint: '2@2026-12-08T00:00:00.000000Z',
  queue_depth: null, last_reading_at: null, created_at: '2026-12-08T00:00:00Z', updated_at: '2026-12-08T00:00:00Z',
};
const TOKEN = 'pae_edge_abcd-the-rest-of-the-secret';

const PLAN: EdgePollPlan = {
  site_id: 1001, fingerprint: '2@2026-12-08T00:00:00Z',
  devices: [{
    device_id: 10, name: 'pv-inverter', host: 'mock-modbus', port: 502, server_address: 1, timeout: null,
    modbus_address_mode: 'zero_based', scan_ranges: { holding: [{ start_index: 0, count: 10 }], input: [], coils: [] },
    points: [{
      device_point_id: 11, name: 'active_power', address: 0, size: 1, data_type: 'uint16',
      byte_order: 'big', word_order: 'msw_first', scale_factor: null, record_enabled: true,
    }],
  }],
};

beforeEach(() => {
  vi.restoreAllMocks();
  vi.spyOn(edgeCollectorsApi, 'pollPlan').mockResolvedValue(PLAN);
});

function renderDialog() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const wrapper = ({ children }: { children: ReactNode }) => <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  const onOpenChange = vi.fn();
  render(<EdgeCollectorDialog site={SITE} onOpenChange={onOpenChange} />, { wrapper });
  return onOpenChange;
}

describe('EdgeCollectorDialog', () => {
  it('pairs a box and shows its token once', async () => {
    vi.spyOn(edgeCollectorsApi, 'get').mockResolvedValue(null);
    const pair = vi.spyOn(edgeCollectorsApi, 'pair').mockResolvedValue({ collector: COLLECTOR, token: TOKEN });
    renderDialog();

    const pairButton = await screen.findByRole('button', { name: 'Pair box' }) as HTMLButtonElement;
    expect(pairButton.disabled).toBe(true); // a name is required
    fireEvent.change(screen.getByLabelText('Box name'), { target: { value: ' box-001 ' } });
    fireEvent.click(pairButton);

    await waitFor(() => expect(pair).toHaveBeenCalledWith(1001, { name: 'box-001', aggregator_host: null, aggregator_port: 502 }));
    expect((await screen.findByTestId('edge-token')).textContent).toBe(TOKEN);
    expect(screen.getByText(/shown only once/)).toBeTruthy();
  });

  it('shows a paired box that never connected, and saves its settings', async () => {
    vi.spyOn(edgeCollectorsApi, 'get').mockResolvedValue(COLLECTOR);
    const update = vi.spyOn(edgeCollectorsApi, 'update').mockResolvedValue(COLLECTOR);
    renderDialog();

    expect(await screen.findByText('Never connected')).toBeTruthy();
    expect(screen.getByText('Not fetched yet')).toBeTruthy();
    expect(screen.queryByTestId('edge-token')).toBeNull();
    fireEvent.change(screen.getByLabelText('Port'), { target: { value: '1502' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save' }));

    await waitFor(() => expect(update).toHaveBeenCalledWith(1001, { name: 'box-001', aggregator_host: '192.168.1.10', aggregator_port: 1502 }));
  });

  it('lists the devices on the box with how it reads them', async () => {
    vi.spyOn(edgeCollectorsApi, 'get').mockResolvedValue({
      ...COLLECTOR,
      devices: [{
        device_id: 10, device_name: 'pv-inverter', state: 'failing', checked_at: new Date().toISOString(),
        last_ok_at: null, error: 'holding 0+10: cannot connect to mock-modbus:502', reported_at: new Date().toISOString(),
      }],
    });
    renderDialog();

    const devices = await screen.findByTestId('edge-devices');
    expect(devices.textContent).toContain('pv-inverter');
    expect(devices.textContent).toContain('Not reading');
    expect(devices.textContent).toContain('cannot connect to mock-modbus:502');
    expect(devices.textContent).toContain('active_power');
  });

  it('replaces the token and shows the new one', async () => {
    vi.spyOn(edgeCollectorsApi, 'get').mockResolvedValue(COLLECTOR);
    vi.spyOn(edgeCollectorsApi, 'replaceToken').mockResolvedValue({ collector: COLLECTOR, token: TOKEN });
    renderDialog();

    fireEvent.click(await screen.findByRole('button', { name: 'Replace token' }));
    expect((await screen.findByTestId('edge-token')).textContent).toBe(TOKEN);
  });

  it('unpairs and closes', async () => {
    vi.spyOn(edgeCollectorsApi, 'get').mockResolvedValue(COLLECTOR);
    const unpair = vi.spyOn(edgeCollectorsApi, 'unpair').mockResolvedValue(COLLECTOR);
    const onOpenChange = renderDialog();

    fireEvent.click(await screen.findByRole('button', { name: 'Unpair' }));
    await waitFor(() => expect(unpair).toHaveBeenCalledWith(1001));
    await waitFor(() => expect(onOpenChange).toHaveBeenCalledWith(false));
  });
});
