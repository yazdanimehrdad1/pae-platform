import { afterEach, describe, expect, it, vi } from 'vitest';
import type { DashboardDefinition } from '@/api/types/siteDashboards';
import { siteDashboardsApi } from '@/api/siteDashboards';

function stubFetch(status: number, body: unknown) {
  const fetchMock = vi.fn().mockResolvedValue(
    new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }),
  );
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

const call = (fetchMock: ReturnType<typeof vi.fn>) => {
  const [url, init] = fetchMock.mock.calls[0];
  return { url: String(url), method: init?.method ?? 'GET', body: init?.body ? JSON.parse(init.body) : undefined };
};

const DEFINITION: DashboardDefinition = {
  schema_version: 1,
  time: { range: '1D', refresh_seconds: 60 },
  panels: [{ type: 'text', id: 'notes', title: 'Notes', grid: { x: 0, y: 0, w: 6, h: 4 }, body: 'Hello' }],
};

afterEach(() => vi.unstubAllGlobals());

describe('siteDashboardsApi', () => {
  it('lists and creates a site\'s dashboards', async () => {
    let fetchMock = stubFetch(200, []);
    await siteDashboardsApi.list('1001');
    expect(call(fetchMock)).toMatchObject({ url: '/api/site-dashboards/site/1001', method: 'GET' });

    fetchMock = stubFetch(201, {});
    await siteDashboardsApi.create('1001', { name: 'Overview', description: '', definition: DEFINITION });
    expect(call(fetchMock)).toEqual({
      url: '/api/site-dashboards/site/1001', method: 'POST', body: { name: 'Overview', description: '', definition: DEFINITION },
    });
  });

  it('updates with the version the edit was made on, reorders and deletes', async () => {
    let fetchMock = stubFetch(200, {});
    await siteDashboardsApi.update('1001', 4, { version: 3, name: 'Main' });
    expect(call(fetchMock)).toEqual({ url: '/api/site-dashboards/site/1001/4', method: 'PUT', body: { version: 3, name: 'Main' } });

    fetchMock = stubFetch(200, []);
    await siteDashboardsApi.reorder('1001', { dashboard_ids: [5, 4] });
    expect(call(fetchMock)).toEqual({ url: '/api/site-dashboards/site/1001/order', method: 'PUT', body: { dashboard_ids: [5, 4] } });

    fetchMock = stubFetch(200, []);
    await siteDashboardsApi.rank('1001', { dashboard_ids: [5, 4] });
    expect(call(fetchMock)).toEqual({ url: '/api/site-dashboards/site/1001/ranking', method: 'PUT', body: { dashboard_ids: [5, 4] } });

    fetchMock = stubFetch(200, {});
    await siteDashboardsApi.remove('1001', 4);
    expect(call(fetchMock)).toMatchObject({ url: '/api/site-dashboards/site/1001/4', method: 'DELETE' });
  });

  it('rejects with backend-ot\'s conflict detail on an outdated version', async () => {
    stubFetch(409, { detail: { error: 'ConflictError', message: 'saved by someone else', current_version: 4 } });
    await expect(siteDashboardsApi.update('1001', 4, { version: 3, name: 'Main' }))
      .rejects.toMatchObject({ status: 409, detail: { current_version: 4 } });
  });

  it('reads the panel types', async () => {
    const fetchMock = stubFetch(200, []);
    await siteDashboardsApi.panelTypes();
    expect(call(fetchMock)).toMatchObject({ url: '/api/site-dashboards/panel-types', method: 'GET' });
  });
});
