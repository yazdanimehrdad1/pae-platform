// @vitest-environment jsdom
import type { ReactNode } from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ApiError } from '@/api/client';
import { devicesApi } from '@/api/devices';
import type { DevicePoint } from '@/api/types/devicePoints';
import { toast } from '@/shared/hooks/useToast';
import { useDevicePoints } from '@/features/devices/hooks/useDevicePoints';

vi.mock('@/shared/hooks/useToast', () => ({ toast: vi.fn() }));

const point = (id: number, category: string, extra: Partial<DevicePoint> = {}) =>
  ({ id, name: `p${id}`, category, deleted_at: null, record_enabled: true, ...extra }) as unknown as DevicePoint;

const POINTS = [
  point(1, 'NATIVE'),
  point(2, 'NATIVE', { record_enabled: false }),
  point(3, 'STANDARDIZED'),
  point(4, 'VIRTUAL'),
  point(5, 'NATIVE', { deleted_at: '2026-12-01T00:00:00Z' }),
];

function renderPoints(deviceId = 12, onDeleted = vi.fn()) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  const wrapper = ({ children }: { children: ReactNode }) => <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  return { ...renderHook(() => useDevicePoints('1001', deviceId, { onDeleted }), { wrapper }), onDeleted };
}

afterEach(() => vi.restoreAllMocks());

const ids = (points: DevicePoint[]) => points.map(candidate => candidate.id);

describe('useDevicePoints', () => {
  it('loads every point, deleted ones included, and groups them', async () => {
    vi.spyOn(devicesApi, 'getPoints').mockResolvedValue(POINTS);
    const { result } = renderPoints();
    await waitFor(() => expect(result.current.activePoints).toHaveLength(4));
    expect(devicesApi.getPoints).toHaveBeenCalledWith('1001', 12, { include_deleted: true });
    expect(ids(result.current.registerPoints)).toEqual([1, 2, 3]);
    expect(ids(result.current.virtualPoints)).toEqual([4]);
    expect(ids(result.current.standardizedPoints)).toEqual([3]);
    expect(ids(result.current.nativePoints)).toEqual([1, 2]);
    expect(ids(result.current.recordedNativePoints)).toEqual([1]);
    expect(ids(result.current.deletedPoints)).toEqual([5]);
  });

  it('waits for a device id (an unloaded device is NaN)', () => {
    const getPoints = vi.spyOn(devicesApi, 'getPoints');
    const { result } = renderPoints(NaN);
    expect(getPoints).not.toHaveBeenCalled();
    expect(result.current.activePoints).toEqual([]);
  });

  it('saves updates one by one, then the new points in one call, and reloads', async () => {
    const getPoints = vi.spyOn(devicesApi, 'getPoints').mockResolvedValue(POINTS);
    vi.spyOn(devicesApi, 'updatePoint').mockResolvedValue(POINTS[0]);
    vi.spyOn(devicesApi, 'bulkUpsertPoints').mockResolvedValue([]);
    const { result } = renderPoints();
    await waitFor(() => expect(getPoints).toHaveBeenCalledTimes(1));

    await act(() => result.current.savePoints.mutateAsync({
      updates: [{ id: 1, payload: { unit: 'kW' } }, { id: 2, payload: { unit: 'V' } }],
      creates: [{ name: 'new' } as never],
    }));
    expect(devicesApi.updatePoint).toHaveBeenNthCalledWith(1, '1001', 12, 1, { unit: 'kW' });
    expect(devicesApi.updatePoint).toHaveBeenNthCalledWith(2, '1001', 12, 2, { unit: 'V' });
    expect(devicesApi.bulkUpsertPoints).toHaveBeenCalledWith('1001', 12, [{ name: 'new' }]);
    expect(toast).toHaveBeenCalledWith({ title: 'Points saved' });
    await waitFor(() => expect(getPoints).toHaveBeenCalledTimes(2));
  });

  it('does not call the bulk endpoint without new points', async () => {
    vi.spyOn(devicesApi, 'getPoints').mockResolvedValue(POINTS);
    vi.spyOn(devicesApi, 'updatePoint').mockResolvedValue(POINTS[0]);
    const bulk = vi.spyOn(devicesApi, 'bulkUpsertPoints');
    const { result } = renderPoints();
    await act(() => result.current.savePoints.mutateAsync({ updates: [{ id: 1, payload: {} }], creates: [] }));
    expect(bulk).not.toHaveBeenCalled();
  });

  it('a hard delete confirms, then runs onDeleted', async () => {
    vi.spyOn(devicesApi, 'getPoints').mockResolvedValue(POINTS);
    vi.spyOn(devicesApi, 'deletePoints').mockResolvedValue([]);
    const { result, onDeleted } = renderPoints();
    await act(() => result.current.deletePoint.mutateAsync({ id: 1, mode: 'hard' }));
    expect(devicesApi.deletePoints).toHaveBeenCalledWith('1001', 12, [1], { mode: 'hard', confirm: true });
    expect(toast).toHaveBeenCalledWith({ title: 'Point permanently deleted' });
    expect(onDeleted).toHaveBeenCalledTimes(1);
  });

  it('a failed delete says why and does not run onDeleted', async () => {
    vi.spyOn(devicesApi, 'getPoints').mockResolvedValue(POINTS);
    vi.spyOn(devicesApi, 'deletePoints').mockRejectedValue(new ApiError(409, { detail: 'Point is linked' }));
    const { result, onDeleted } = renderPoints();
    await act(async () => {
      await expect(result.current.deletePoint.mutateAsync({ id: 1, mode: 'soft' })).rejects.toThrow('Point is linked');
    });
    expect(toast).toHaveBeenCalledWith({ title: 'Failed to delete point', description: 'Point is linked', variant: 'destructive' });
    expect(onDeleted).not.toHaveBeenCalled();
  });
});
