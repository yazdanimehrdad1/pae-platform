// @vitest-environment jsdom
import type { ReactNode } from 'react';
import { beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { cloudLinksApi } from '@/api/cloudLinks';
import type { CloudLink } from '@/api/types/cloudLinks';
import type { SiteRecord } from '@/api/types/sites';
import { CloudLinkDialog } from '@/features/sites/components/CloudLinkDialog';

vi.mock('@/shared/hooks/useToast', () => ({ toast: vi.fn() }));

const SITE: SiteRecord = {
  site_id: 1001, client_id: 'alpha-corp', name: 'Alpha Solar Farm', operator: 'PAE', capacity: '5 MW', device_count: 3,
  description: null, profile: null, timezone: 'UTC', acquisition_mode: 'cloud',
  created_at: '2026-09-24T00:00:00Z', updated_at: '2026-09-25T00:00:00Z', last_update: '2026-09-25T00:00:00Z',
};
const LINK: CloudLink = {
  site_id: 1001, aggregator_host: '10.8.0.12', aggregator_port: 1502, link_type: 'vpn',
  allow_list_risk_accepted: false, created_at: '2026-12-08T00:00:00Z', updated_at: '2026-12-08T00:00:00Z',
};

beforeAll(() => {
  Element.prototype.hasPointerCapture ??= () => false; // Radix Select
  Element.prototype.releasePointerCapture ??= () => {};
  Element.prototype.scrollIntoView ??= () => {};
});

beforeEach(() => vi.restoreAllMocks());

function renderDialog() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const wrapper = ({ children }: { children: ReactNode }) => <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  const onOpenChange = vi.fn();
  render(<CloudLinkDialog site={SITE} onOpenChange={onOpenChange} />, { wrapper });
  return onOpenChange;
}

const saveButton = () => screen.getByRole('button', { name: 'Save' }) as HTMLButtonElement;

describe('CloudLinkDialog', () => {
  it('says the site uses the default aggregator when it has no link, and saves a VPN link', async () => {
    vi.spyOn(cloudLinksApi, 'get').mockResolvedValue(null);
    const put = vi.spyOn(cloudLinksApi, 'put').mockResolvedValue(LINK);
    const onOpenChange = renderDialog();

    expect(await screen.findByText(/uses the default aggregator/)).toBeTruthy();
    expect(saveButton().disabled).toBe(true);
    expect(screen.queryByRole('button', { name: 'Use default aggregator' })).toBeNull();

    fireEvent.change(screen.getByLabelText('Aggregator host'), { target: { value: ' 10.8.0.12 ' } });
    fireEvent.change(screen.getByLabelText('Port'), { target: { value: '1502' } });
    fireEvent.click(saveButton());

    await waitFor(() => expect(put).toHaveBeenCalledWith(1001, {
      aggregator_host: '10.8.0.12', aggregator_port: 1502, link_type: 'vpn', allow_list_risk_accepted: false,
    }));
    await waitFor(() => expect(onOpenChange).toHaveBeenCalledWith(false));
  });

  it('needs the accepted risk before an allow-list link can be saved', async () => {
    vi.spyOn(cloudLinksApi, 'get').mockResolvedValue(LINK);
    const put = vi.spyOn(cloudLinksApi, 'put').mockResolvedValue(LINK);
    renderDialog();
    await waitFor(() => expect((screen.getByLabelText('Aggregator host') as HTMLInputElement).value).toBe('10.8.0.12'));

    fireEvent.pointerDown(screen.getByRole('combobox', { name: 'Link' }), { button: 0, ctrlKey: false, pointerType: 'mouse' });
    fireEvent.click(await screen.findByRole('option', { name: 'Public IP allow-list' }));
    expect(saveButton().disabled).toBe(true);

    fireEvent.click(screen.getByRole('checkbox'));
    expect(saveButton().disabled).toBe(false);
    fireEvent.click(saveButton());
    await waitFor(() => expect(put).toHaveBeenCalledWith(1001, expect.objectContaining({ link_type: 'allow_list', allow_list_risk_accepted: true })));
  });

  it('removes the link to go back to the default aggregator', async () => {
    vi.spyOn(cloudLinksApi, 'get').mockResolvedValue(LINK);
    const remove = vi.spyOn(cloudLinksApi, 'remove').mockResolvedValue(LINK);
    renderDialog();

    fireEvent.click(await screen.findByRole('button', { name: 'Use default aggregator' }));
    await waitFor(() => expect(remove).toHaveBeenCalledWith(1001));
  });
});
