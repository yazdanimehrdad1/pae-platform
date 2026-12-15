import { describe, expect, it, vi } from 'vitest';
import { ApiError, attachmentFileName, client, getErrorMessage, isClientError, isUnauthorized, onUnauthorized } from '@/api/client';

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

  it('throws an ApiError carrying the FastAPI detail on a non-2xx response', async () => {
    stubFetch(404, { detail: 'Site 9 not found' });

    const error = await client.get('/sites/9').catch((caught: unknown) => caught);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toBeInstanceOf(Error);
    expect(error).toMatchObject({ detail: 'Site 9 not found', status: 404, message: 'Site 9 not found' });
    expect(getErrorMessage(error)).toBe('Site 9 not found');
  });

  it('keeps a structured detail and the request id', async () => {
    const detail = { error: 'ConflictError', message: 'Stale revision', current_version: 4 };
    stubFetch(503, { detail, request_id: 'abc123' });

    const error = await client.get('/sites').catch((caught: unknown) => caught);

    expect(error).toMatchObject({ detail, status: 503, request_id: 'abc123' });
    expect(getErrorMessage(error)).toBe('Stale revision');
  });

  it('throws an ApiError without detail when the error body is not JSON', async () => {
    stubFetch(502, '<html>Bad Gateway</html>');

    const error = await client.get('/sites').catch((caught: unknown) => caught);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 502, detail: undefined, message: 'Request failed with status 502' });
    expect(getErrorMessage(error, 'Could not load the sites')).toBe('Could not load the sites');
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

describe('isClientError', () => {
  it('is true for 4xx answers only', () => {
    expect(isClientError(new ApiError(404, {}))).toBe(true);
    expect(isClientError({ status: 401 })).toBe(true);
    expect(isClientError(new ApiError(500, {}))).toBe(false);
    expect(isClientError(new Error('network down'))).toBe(false);
    expect(isClientError(null)).toBe(false);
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

describe('attachmentFileName', () => {
  it("reads an attachment's file name, or null without one", () => {
    expect(attachmentFileName('attachment; filename="Site_A-historian-2026-12-13.zip"')).toBe('Site_A-historian-2026-12-13.zip');
    expect(attachmentFileName('inline')).toBeNull();
    expect(attachmentFileName(null)).toBeNull();
  });
});
