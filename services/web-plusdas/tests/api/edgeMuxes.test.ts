import { afterEach, describe, expect, it, vi } from 'vitest';
import { edgeMuxesApi } from '@/api/edgeMuxes';

function stubFetch(status: number, body: unknown) {
  const fetchMock = vi.fn().mockImplementation(() =>
    Promise.resolve(new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })),
  );
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

afterEach(() => vi.unstubAllGlobals());

const SETTINGS = { name: 'box-001', aggregator_host: null, aggregator_port: 502 };

describe('edgeMuxesApi', () => {
  it('get reads the site mux', async () => {
    const fetchMock = stubFetch(200, { site_id: 7 });
    expect(await edgeMuxesApi.get(7)).toEqual({ site_id: 7 });
    expect(fetchMock.mock.calls[0][0]).toBe('/api/edge-muxes/site/7');
  });

  it('get is null when none is paired (404)', async () => {
    stubFetch(404, { detail: { error: 'NotFoundError', message: 'none' } });
    expect(await edgeMuxesApi.get(7)).toBeNull();
  });

  it('get still throws other errors', async () => {
    stubFetch(500, { detail: 'boom' });
    await expect(edgeMuxesApi.get(7)).rejects.toThrow();
  });

  it('pollPlan reads the plan the site box reads', async () => {
    const fetchMock = stubFetch(200, { site_id: 7, fingerprint: '2@x', devices: [] });
    expect((await edgeMuxesApi.pollPlan(7)).fingerprint).toBe('2@x');
    expect(fetchMock.mock.calls[0][0]).toBe('/api/edge-muxes/site/7/poll-plan');
  });

  it('pair POSTs the settings', async () => {
    const fetchMock = stubFetch(201, { token: 't' });
    await edgeMuxesApi.pair(7, SETTINGS);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/api/edge-muxes/site/7');
    expect(init.method).toBe('POST');
    expect(JSON.parse(init.body as string)).toEqual(SETTINGS);
  });

  it('update PUTs, replaceToken POSTs to /token, unpair DELETEs', async () => {
    const fetchMock = stubFetch(200, {});
    await edgeMuxesApi.update(7, SETTINGS);
    await edgeMuxesApi.replaceToken(7);
    await edgeMuxesApi.unpair(7);
    expect(fetchMock.mock.calls.map(([url, init]) => [url, init.method])).toEqual([
      ['/api/edge-muxes/site/7', 'PUT'],
      ['/api/edge-muxes/site/7/token', 'POST'],
      ['/api/edge-muxes/site/7', 'DELETE'],
    ]);
  });
});
