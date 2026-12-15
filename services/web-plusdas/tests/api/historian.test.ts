import { afterEach, describe, expect, it, vi } from 'vitest';
import { historianApi } from '@/api/historian';

function stubFetch(body: unknown) {
  const fetchMock = vi.fn().mockResolvedValue(
    new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } }),
  );
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

afterEach(() => vi.unstubAllGlobals());

describe('historianApi.getRecentReadings', () => {
  it("asks for every point's newest N readings, with no time window and no point ids", async () => {
    const fetchMock = stubFetch({ meta: {}, readings: {} });
    await historianApi.getRecentReadings('1001', '2', 10);
    expect(String(fetchMock.mock.calls[0][0])).toBe('/api/device-point-readings/timeseries/site/1001/device/2?limit=10');
  });
});

describe('historianApi.getDevicePointReadings', () => {
  it('sends a chart request as max_points, with no limit', async () => {
    const fetchMock = stubFetch({ meta: {}, readings: {} });
    await historianApi.getDevicePointReadings({ siteId: '1002', deviceId: '3', pointIds: ['5', '6'], timeRange: '1W', maxPoints: 2000 });
    expect(String(fetchMock.mock.calls[0][0])).toBe(
      '/api/device-point-readings/timeseries/site/1002/device/3?point_ids=5%2C6&max_points=2000&time_range=1W',
    );
  });

  it('sends no max_points when not asked', async () => {
    const fetchMock = stubFetch({ meta: {}, readings: {} });
    await historianApi.getDevicePointReadings({ siteId: '1002', deviceId: '3', pointIds: ['5'], startTime: 'a', endTime: 'b' });
    expect(String(fetchMock.mock.calls[0][0])).toBe('/api/device-point-readings/timeseries/site/1002/device/3?point_ids=5&start_time=a&end_time=b');
  });
});

describe('historianApi aggregates', () => {
  it('asks for a heatmap of one point over a time range, in a time zone', async () => {
    const fetchMock = stubFetch({ cells: [] });
    await historianApi.getHeatmap({ siteId: '1001', pointId: 7, timeRange: '1W', tz: 'America/Los_Angeles' });
    expect(String(fetchMock.mock.calls[0][0])).toBe(
      '/api/device-point-readings/heatmap/site/1001?point_id=7&time_range=1W&tz=America%2FLos_Angeles',
    );
  });

  it('asks for a histogram of comma-joined points, with bins and only the edges given', async () => {
    const fetchMock = stubFetch({ points: [] });
    await historianApi.getHistogram({ siteId: '1001', pointIds: [7, 8], timeRange: '1D', bins: 20, min: 0, max: null });
    expect(String(fetchMock.mock.calls[0][0])).toBe(
      '/api/device-point-readings/histogram/site/1001?point_ids=7%2C8&time_range=1D&bins=20&min=0',
    );
  });

  it('sends a raw readings limit for a table', async () => {
    const fetchMock = stubFetch({ meta: {}, readings: {} });
    await historianApi.getDevicePointReadings({ siteId: '1001', deviceId: '2', pointIds: ['5'], timeRange: '1D', limit: 10000 });
    expect(String(fetchMock.mock.calls[0][0])).toBe(
      '/api/device-point-readings/timeseries/site/1001/device/2?point_ids=5&limit=10000&time_range=1D',
    );
  });
});

describe('historianApi.exportTrends', () => {
  it('posts the request and answers the file with the name its Content-Disposition gives', async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response('timestamp (UTC),A / B\n', {
        status: 200,
        headers: { 'Content-Type': 'text/csv', 'Content-Disposition': 'attachment; filename="Site_A-T-2026-12-13.csv"' },
      }),
    );
    vi.stubGlobal('fetch', fetchMock);
    const request = { trends: [{ name: 'T', point_ids: [1] }], time_range: '1D' as const, tz: 'UTC' };

    const file = await historianApi.exportTrends('1001', request);

    expect(String(fetchMock.mock.calls[0][0])).toBe('/api/historian-exports/site/1001');
    expect(fetchMock.mock.calls[0][1]).toMatchObject({ method: 'POST', body: JSON.stringify(request) });
    expect(file.fileName).toBe('Site_A-T-2026-12-13.csv');
    expect(await file.blob.text()).toBe('timestamp (UTC),A / B\n');
  });
});
