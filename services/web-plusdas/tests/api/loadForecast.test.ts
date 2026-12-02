import { afterEach, describe, expect, it, vi } from 'vitest';
import { loadForecastApi, toLoadForecastSeries } from '@/api/loadForecast';
import type { LoadForecastResponse } from '@/api/types/loadForecast';

const RESPONSE: LoadForecastResponse = {
  site_id: 1001, method: 'similar_day', issued_at: '2026-10-21T11:00:00Z', resolution_minutes: 15,
  interval_convention: '', units: { load_kw: 'kW' },
  intervals: [
    { interval_start: '2026-10-21T12:00:00Z', interval_end: '2026-10-21T12:15:00Z', load_kw: 300, days_used: 10 },
    { interval_start: '2026-10-21T12:15:00Z', interval_end: '2026-10-21T12:30:00Z', load_kw: 320, days_used: 10 },
  ],
};

function json(body: unknown, status = 200) {
  return new Response(body === null ? null : JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
}

afterEach(() => vi.unstubAllGlobals());

describe('loadForecastApi', () => {
  it('reads the series on the intelli-gateway origin path', async () => {
    const fetchMock = vi.fn().mockResolvedValue(json(RESPONSE));
    vi.stubGlobal('fetch', fetchMock);

    await loadForecastApi.getSeries('1001', '2026-10-21T00:00:00.000Z', '2026-10-22T00:00:00.000Z');

    const url = new URL(fetchMock.mock.calls[0][0], 'http://web.test');
    expect(url.pathname).toBe('/intelli-gateway-api/v1/sites/1001/load-forecast/series');
    expect(url.searchParams.get('start')).toBe('2026-10-21T00:00:00.000Z');
    expect(url.searchParams.get('end')).toBe('2026-10-22T00:00:00.000Z');
  });

  it('puts and deletes the source point', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(json({ site_id: 1001, device_id: 41, point_id: 410, updated_by: '7', updated_at: '2026-10-21T11:00:00Z' }))
      .mockResolvedValueOnce(new Response(null, { status: 204 }));
    vi.stubGlobal('fetch', fetchMock);

    await loadForecastApi.setSource('1001', { device_id: 41, point_id: 410 });
    await loadForecastApi.deleteSource('1001');

    const [putUrl, putInit] = fetchMock.mock.calls[0];
    expect(new URL(putUrl, 'http://web.test').pathname).toBe('/intelli-gateway-api/v1/sites/1001/load-forecast/source');
    expect(putInit.method).toBe('PUT');
    expect(JSON.parse(putInit.body)).toEqual({ device_id: 41, point_id: 410 });
    expect(fetchMock.mock.calls[1][1].method).toBe('DELETE');
  });
});

describe('toLoadForecastSeries', () => {
  it('gives the site load its interval values, a closing sample and its unit; ignores other ids', () => {
    const series = toLoadForecastSeries(RESPONSE, ['lf:site:load_kw', 'fc:site:pv_ac_kw', '7']);
    expect(Object.keys(series)).toEqual(['lf:site:load_kw']);
    expect(series['lf:site:load_kw'].timeseries).toEqual([
      { time: '2026-10-21T12:00:00Z', value: 300 },
      { time: '2026-10-21T12:15:00Z', value: 320 },
      { time: '2026-10-21T12:30:00Z', value: 320 },
    ]);
    expect(series['lf:site:load_kw'].unit).toBe('kW');
  });
});
