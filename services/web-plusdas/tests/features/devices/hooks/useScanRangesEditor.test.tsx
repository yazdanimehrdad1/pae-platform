// @vitest-environment jsdom
import type { ReactNode } from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ApiError } from '@/api/client';
import { devicesApi } from '@/api/devices';
import type { DeviceRecord } from '@/api/types/devices';
import { toast } from '@/shared/hooks/useToast';
import { useScanRangesEditor } from '@/features/devices/hooks/useScanRangesEditor';

vi.mock('@/shared/hooks/useToast', () => ({ toast: vi.fn() }));

const RECORD = {
  device_id: 12, scan_ranges: { holding: [{ start_index: 0, count: 10 }], input: [], coils: [] },
} as unknown as DeviceRecord;

function renderEditor(liveDevice: DeviceRecord | undefined = RECORD) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  const wrapper = ({ children }: { children: ReactNode }) => <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  return renderHook(() => useScanRangesEditor('1001', 12, liveDevice), { wrapper });
}

afterEach(() => vi.restoreAllMocks());

describe('useScanRangesEditor', () => {
  it('edits a draft of the current ranges and saves it as numbers', async () => {
    const setScanRanges = vi.spyOn(devicesApi, 'setScanRanges').mockResolvedValue(RECORD.scan_ranges!);
    const { result } = renderEditor();

    act(() => result.current.startEditing());
    expect(result.current.isEditing).toBe(true);
    expect(result.current.draft?.holding).toEqual([{ start_index: '0', count: '10' }]);

    act(() => result.current.addRow('coils'));
    expect(result.current.isDraftValid).toBe(false);
    act(() => result.current.updateRow('coils', 0, 'start_index', '5'));
    act(() => result.current.updateRow('coils', 0, 'count', '2'));
    expect(result.current.isDraftValid).toBe(true);

    act(() => result.current.save());
    await waitFor(() => expect(result.current.isEditing).toBe(false));
    expect(setScanRanges).toHaveBeenCalledWith('1001', 12, {
      holding: [{ start_index: 0, count: 10 }], input: [], coils: [{ start_index: 5, count: 2 }],
    });
    expect(result.current.draft).toBeNull();
    expect(toast).toHaveBeenCalledWith({ title: 'Scan ranges saved and locked' });
  });

  it('does not send an invalid draft', () => {
    const setScanRanges = vi.spyOn(devicesApi, 'setScanRanges');
    const { result } = renderEditor();
    act(() => result.current.startEditing());
    act(() => result.current.updateRow('holding', 0, 'count', '0'));
    act(() => result.current.save());
    expect(setScanRanges).not.toHaveBeenCalled();
  });

  it('keeps editing and says why when the save fails', async () => {
    vi.spyOn(devicesApi, 'setScanRanges').mockRejectedValue(new ApiError(422, { detail: 'Overlapping ranges' }));
    const { result } = renderEditor();
    act(() => result.current.startEditing());
    act(() => result.current.save());
    await waitFor(() => expect(toast).toHaveBeenCalledWith(expect.objectContaining({ title: 'Failed to save scan ranges', variant: 'destructive' })));
    expect(result.current.isEditing).toBe(true);
    expect(result.current.draft).not.toBeNull();
  });

  it('cancels back to no draft, and removes a row', () => {
    const { result } = renderEditor();
    act(() => result.current.startEditing());
    act(() => result.current.removeRow('holding', 0));
    expect(result.current.draft?.holding).toEqual([]);
    act(() => result.current.cancelEditing());
    expect(result.current).toMatchObject({ isEditing: false, draft: null });
  });
});
