import { describe, expect, it, vi } from 'vitest';
import { client, getErrorMessage, isUnauthorized, onUnauthorized } from '@/api/client';

function stubFetch(status: number, body: unknown) {
  const fetchMock = vi.fn().mockResolvedValue(
    new Response(typeof body === 'string' ? body : JSON.stringify(body), {
      status,
      statusText: status === 200 ? 'OK' : 'Error',
      headers: { 'Content-Type': 'application/json' },
    }),
  );
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

describe('client', () => {
  it('calls the API on the same origin under /api, uncached', async () => {
    const fetchMock = stubFetch(200, [{ site_id: 1 }]);

    await expect(client.get('/sites')).resolves.toEqual([{ site_id: 1 }]);

    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/api/sites');
    expect(init.cache).toBe('no-store');
  });

  it('sends JSON bodies for writes', async () => {
    const fetchMock = stubFetch(200, { site_id: 1 });

    await client.post('/sites', { name: 'Alpha' });

    const [, init] = fetchMock.mock.calls[0];
    expect(init.method).toBe('POST');
    expect(init.body).toBe('{"name":"Alpha"}');
    expect(init.headers['Content-Type']).toBe('application/json');
  });

  it('throws the FastAPI error body on a non-2xx response', async () => {
    stubFetch(404, { detail: 'Site 9 not found' });

    const error = await client.get('/sites/9').catch((caught: unknown) => caught);

    expect(error).toEqual({ detail: 'Site 9 not found', status: 404 });
    expect(getErrorMessage(error)).toBe('Site 9 not found');
  });

  it('throws a code/message fallback when the error body is not JSON', async () => {
    stubFetch(502, '<html>Bad Gateway</html>');

    await expect(client.get('/sites')).rejects.toEqual({ code: '502', message: 'Error', status: 502 });
  });
});

describe('getErrorMessage', () => {
  it('reads a structured detail message', () => {
    expect(getErrorMessage({ detail: { error: 'ConfirmationRequired', message: 'Set confirm=true' } }))
      .toBe('Set confirm=true');
  });

  it('adds the request id to a server-side failure', () => {
    expect(getErrorMessage({ detail: 'Site data is unavailable right now.', request_id: 'abc123', status: 503 }))
      .toBe('Site data is unavailable right now. (request id abc123)');
  });

  it('leaves the request id out of a 4xx message', () => {
    expect(getErrorMessage({ detail: 'site not found', request_id: 'abc123', status: 404 })).toBe('site not found');
  });

  it('falls back when the error has no usable message', () => {
    expect(getErrorMessage({ something: 'else' }, 'Save failed')).toBe('Save failed');
  });
});

describe('client and an ended session', () => {
  it('tells the listeners about a 401 and marks the error, on any API', async () => {
    stubFetch(401, { detail: 'not logged in' });
    const listener = vi.fn();
    const unsubscribe = onUnauthorized(listener);

    const error = await client.get('/sites').catch((caught: unknown) => caught);

    expect(listener).toHaveBeenCalledTimes(1);
    expect(isUnauthorized(error)).toBe(true);
    unsubscribe();
    await client.get('/sites').catch(() => undefined);
    expect(listener).toHaveBeenCalledTimes(1);
  });

  it('does not call them for other errors', async () => {
    stubFetch(403, { detail: 'requires the admin role' });
    const listener = vi.fn();
    const unsubscribe = onUnauthorized(listener);

    const error = await client.get('/sites').catch((caught: unknown) => caught);

    expect(listener).not.toHaveBeenCalled();
    expect(isUnauthorized(error)).toBe(false);
    unsubscribe();
  });
});
