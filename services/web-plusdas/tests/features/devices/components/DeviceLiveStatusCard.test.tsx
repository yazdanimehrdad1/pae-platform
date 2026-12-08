// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import type { PingResult } from '@/api/types/devices';
import { DeviceLiveStatusCard } from '@/features/devices/components/DeviceLiveStatusCard';

const RESULT = {
  read_from_aggregator: true,
  aggregator: { reachable: true, latency_ms: 1.234, host: '10.0.0.1', port: 502, error: null },
  device: { reachable: false, latency_ms: null, host: '10.0.0.5', port: 1502, error: 'timed out' },
} as unknown as PingResult;

describe('DeviceLiveStatusCard', () => {
  it("shows both probes and which one the poller reads from", () => {
    const onPing = vi.fn();
    render(<DeviceLiveStatusCard pingResult={RESULT} pingError={null} isPinging={false} onPing={onPing} />);
    fireEvent.click(screen.getByRole('button', { name: 'Ping' }));
    expect(onPing).toHaveBeenCalled();
    expect(screen.getByText('1.23 ms')).toBeTruthy();
    expect(screen.getByText('10.0.0.5:1502')).toBeTruthy();
    expect(screen.getByText('timed out')).toBeTruthy();
    expect(screen.getAllByText('Used for reads')).toHaveLength(1);
    expect(screen.getByText('Used for reads').parentElement?.textContent).toContain('Aggregator');
  });

  it('shows the error while a ping failed, and disables Ping while one runs', () => {
    render(<DeviceLiveStatusCard pingResult={null} pingError="Ping request failed" isPinging onPing={vi.fn()} />);
    expect(screen.getByText('Ping request failed')).toBeTruthy();
    expect((screen.getByRole('button', { name: 'Pinging...' }) as HTMLButtonElement).disabled).toBe(true);
    expect(screen.queryByText('Reachable')).toBeNull();
  });
});
