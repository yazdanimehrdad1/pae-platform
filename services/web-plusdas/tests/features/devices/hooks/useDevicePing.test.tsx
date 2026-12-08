// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, renderHook } from '@testing-library/react';
import { devicesApi } from '@/api/devices';
import type { PingResult } from '@/api/types/devices';
import { useDevicePing } from '@/features/devices/hooks/useDevicePing';

const RESULT = {
  read_from_aggregator: false,
  aggregator: { reachable: false, latency_ms: null, host: '10.0.0.1', port: 502, error: 'timeout' },
  device: { reachable: true, latency_ms: 1.5, host: '10.0.0.5', port: 502, error: null },
} as unknown as PingResult;

afterEach(() => vi.restoreAllMocks());

describe('useDevicePing', () => {
  it('pings the device and keeps the result', async () => {
    vi.spyOn(devicesApi, 'ping').mockResolvedValue(RESULT);
    const { result } = renderHook(() => useDevicePing('1001', '12'));
    await act(() => result.current.ping());
    expect(devicesApi.ping).toHaveBeenCalledWith('1001', '12');
    expect(result.current).toMatchObject({ pingResult: RESULT, pingError: null, isPinging: false });
  });

  it('reports a failed request and clears the last result', async () => {
    const ping = vi.spyOn(devicesApi, 'ping').mockResolvedValueOnce(RESULT).mockRejectedValueOnce(new Error('boom'));
    const { result } = renderHook(() => useDevicePing('1001', '12'));
    await act(() => result.current.ping());
    await act(() => result.current.ping());
    expect(ping).toHaveBeenCalledTimes(2);
    expect(result.current).toMatchObject({ pingResult: null, pingError: 'Ping request failed', isPinging: false });
  });

  it('does nothing before the site and device are known', async () => {
    const ping = vi.spyOn(devicesApi, 'ping');
    const { result } = renderHook(() => useDevicePing(undefined, '12'));
    await act(() => result.current.ping());
    expect(ping).not.toHaveBeenCalled();
  });
});
