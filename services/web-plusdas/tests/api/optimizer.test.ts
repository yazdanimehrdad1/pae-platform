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

  it('previews unsaved profile inputs with POST', async () => {
    const fetchMock = stubFetch(200, {});
    const body = { timezone: 'America/Chicago', load: { kind: 'typical' as const, load_type: 'office' as const, min_kw: 50, max_kw: 300, year: 2025 }, pv: null };
    await optimizerApi.previewProfiles(body);
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe('/optimizer-api/sizing/preview');
    expect(init.method).toBe('POST');
    expect(JSON.parse(init.body as string)).toEqual(body);
  });

  it('imports a rate into the tariff library and refreshes it', async () => {
    const fetchMock = stubFetch(200, { id: 2 });
    const rate = { label: 'abc12345', name: 'B-19', utility: 'PG&E' } as never;
    await optimizerApi.importUrdbTariff({ rate });
    await optimizerApi.refreshUrdbTariff(2, { rate });
    expect(fetchMock.mock.calls[0][0]).toBe('/optimizer-api/tariffs/urdb');
    expect(fetchMock.mock.calls[1][0]).toBe('/optimizer-api/tariffs/2/urdb');
    expect((fetchMock.mock.calls[1][1] as RequestInit).method).toBe('POST');
  });

  it('reads one version of a tariff and deletes a tariff', async () => {
    const fetchMock = stubFetch(200, {});
    await optimizerApi.getTariffVersion(4, 2);
    expect(fetchMock.mock.calls[0][0]).toBe('/optimizer-api/tariffs/4/versions/2');
    const deleteMock = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal('fetch', deleteMock);
    await optimizerApi.deleteTariff(4);
    expect(deleteMock.mock.calls[0][0]).toBe('/optimizer-api/tariffs/4');
    expect((deleteMock.mock.calls[0][1] as RequestInit).method).toBe('DELETE');
  });
});
