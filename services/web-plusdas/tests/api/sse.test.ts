import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiError, onUnauthorized } from '@/api/client';
import { streamSse } from '@/api/sse';

function stubFetch(status: number, body: string) {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(body, { status, statusText: status === 200 ? 'OK' : 'Error' })));
}

const open = (onEvent = vi.fn()) =>
  streamSse('/api/stream', { method: 'GET', signal: new AbortController().signal }, onEvent);

describe('streamSse', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('passes each event block to the callback', async () => {
    stubFetch(200, 'event: snapshot\ndata: {"a":1}\n\ndata: tick\n\n');
    const onEvent = vi.fn();

    await open(onEvent);

    expect(onEvent.mock.calls.map(([event]) => event)).toEqual([
      { event: 'snapshot', data: '{"a":1}' },
      { event: 'message', data: 'tick' },
    ]);
  });

  it('tells the 401 listeners when the session has ended, so the page goes to login', async () => {
    stubFetch(401, JSON.stringify({ detail: 'not logged in' }));
    const listener = vi.fn();
    const unsubscribe = onUnauthorized(listener);

    const error = await open().catch((caught: unknown) => caught);

    expect(listener).toHaveBeenCalledTimes(1);
    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 401, message: 'not logged in' });
    unsubscribe();
  });

  it('does not call them for other errors, and says what failed', async () => {
    stubFetch(409, '<html></html>');
    const listener = vi.fn();
    const unsubscribe = onUnauthorized(listener);

    const error = await open().catch((caught: unknown) => caught);

    expect(listener).not.toHaveBeenCalled();
    expect(error).toMatchObject({ status: 409, message: 'Modbus stream request failed: 409 Error' });
    unsubscribe();
  });
});
