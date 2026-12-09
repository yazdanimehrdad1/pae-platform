import { afterEach, describe, expect, it, vi } from 'vitest';
import type { CloudLink } from '@/api/types/cloudLinks';
import { cloudLinksApi } from '@/api/cloudLinks';

function stubFetch(status: number, body: unknown) {
  const fetchMock = vi.fn().mockImplementation(async () =>
    new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }),
  );
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

const LINK: CloudLink = {
  site_id: 1001, aggregator_host: '10.8.0.12', aggregator_port: 1502, link_type: 'vpn',
  allow_list_risk_accepted: false, created_at: '2026-12-08T00:00:00Z', updated_at: '2026-12-08T00:00:00Z',
};

afterEach(() => vi.unstubAllGlobals());

describe('cloudLinksApi', () => {
  it('reads the site link', async () => {
    const fetchMock = stubFetch(200, LINK);
    expect(await cloudLinksApi.get(1001)).toEqual(LINK);
    expect(fetchMock.mock.calls[0][0]).toBe('/api/cloud-links/site/1001');
  });

  it('reads a missing link (404) as null: the site uses the default aggregator', async () => {
    stubFetch(404, { detail: { error: 'NotFoundError', message: 'Site 1001 has no cloud link' } });
    expect(await cloudLinksApi.get(1001)).toBeNull();
  });

  it('still throws other errors', async () => {
    stubFetch(500, { detail: 'boom' });
    await expect(cloudLinksApi.get(1001)).rejects.toThrow();
  });

  it('saves with PUT and deletes with DELETE', async () => {
    const fetchMock = stubFetch(200, LINK);
    await cloudLinksApi.put(1001, { aggregator_host: '10.8.0.12', aggregator_port: 1502, link_type: 'vpn', allow_list_risk_accepted: false });
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/api/cloud-links/site/1001');
    expect(init.method).toBe('PUT');
    expect(JSON.parse(init.body)).toEqual({ aggregator_host: '10.8.0.12', aggregator_port: 1502, link_type: 'vpn', allow_list_risk_accepted: false });

    await cloudLinksApi.remove(1001);
    expect(fetchMock.mock.calls[1][1].method).toBe('DELETE');
  });
});
