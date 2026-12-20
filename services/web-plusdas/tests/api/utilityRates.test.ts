import { describe, expect, it, vi } from 'vitest';
import { utilityRatesApi } from '@/api/utilityRates';

function stubFetch(body: unknown) {
  const fetchMock = vi.fn().mockImplementation(() => Promise.resolve(
    new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } }),
  ));
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

describe('utilityRatesApi', () => {
  it('searches near a location on the gateway origin path, commercial by default', async () => {
    const fetchMock = stubFetch({ items: [], truncated: false });
    await utilityRatesApi.search({ location: '94103', radiusMiles: 5 });
    expect(fetchMock.mock.calls[0][0]).toBe('/intelli-gateway-api/v1/utility-rates?sector=Commercial&location=94103&radius_miles=5');
  });

  it('reads a rate and its status with the label escaped', async () => {
    const fetchMock = stubFetch({});
    await utilityRatesApi.get('abc 123');
    await utilityRatesApi.status('abc123');
    expect(fetchMock.mock.calls[0][0]).toBe('/intelli-gateway-api/v1/utility-rates/abc%20123');
    expect(fetchMock.mock.calls[1][0]).toBe('/intelli-gateway-api/v1/utility-rates/abc123/status');
  });
});
