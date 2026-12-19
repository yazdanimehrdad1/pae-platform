import { describe, expect, it, vi } from 'vitest';
import { optimizerApi } from '@/api/optimizer';

function stubFetch(status: number, body: unknown) {
  // A new Response per call: a body can be read only once.
  const fetchMock = vi.fn().mockImplementation(() => Promise.resolve(
    new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }),
  ));
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

describe('optimizerApi', () => {
  it('lists studies on the optimizer origin path', async () => {
    const fetchMock = stubFetch(200, []);
    await optimizerApi.listStudies();
    expect(fetchMock.mock.calls[0][0]).toBe('/optimizer-api/sizing/studies');
  });

  it('replaces a study with PUT and its body', async () => {
    const fetchMock = stubFetch(200, { id: 3 });
    await optimizerApi.replaceStudy(3, { name: 'Site 7', inputs: { objective: 'peak_shaving' } });
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe('/optimizer-api/sizing/studies/3');
    expect(init.method).toBe('PUT');
    expect(JSON.parse(init.body as string)).toEqual({ name: 'Site 7', inputs: { objective: 'peak_shaving' } });
  });

  it('runs and reads the checklist of a study', async () => {
    const fetchMock = stubFetch(200, {});
    await optimizerApi.runStudy(5);
    await optimizerApi.getChecklist(5);
    expect(fetchMock.mock.calls[0][0]).toBe('/optimizer-api/sizing/studies/5/run');
    expect((fetchMock.mock.calls[0][1] as RequestInit).method).toBe('POST');
    expect(fetchMock.mock.calls[1][0]).toBe('/optimizer-api/sizing/studies/5/checklist');
  });
});
