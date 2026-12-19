import { afterEach, describe, expect, it, vi } from 'vitest';
import { powerflowApi } from '@/api/powerflow';

function stubFetch(status: number, body: unknown, contentType = 'application/json') {
  const text = typeof body === 'string' ? body : JSON.stringify(body);
  // A fresh Response per call: a body can only be read once.
  const fetchMock = vi.fn().mockImplementation(async () => new Response(text, { status, headers: { 'Content-Type': contentType } }));
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

afterEach(() => vi.unstubAllGlobals());

describe('powerflowApi', () => {
  it('calls the simulator same-origin under /powerflow-api', async () => {
    const body = { active: 'a', stored_active: 'a', sites: [{ name: 'a', category: 'default' }] };
    const fetchMock = stubFetch(200, body);
    await expect(powerflowApi.listSites()).resolves.toEqual(body);
    expect(fetchMock.mock.calls[0][0]).toBe('/powerflow-api/sites');
  });

  it('activates a site with POST and an encoded name', async () => {
    const fetchMock = stubFetch(200, {});
    await powerflowApi.activateSite('my site');
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/powerflow-api/sites/my%20site/activate');
    expect(init.method).toBe('POST');
  });

  it('duplicates a site with the new name in the body', async () => {
    const fetchMock = stubFetch(201, {});
    await powerflowApi.duplicateSite('2bess_1pv', 'my_copy');
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/powerflow-api/sites/2bess_1pv/duplicate');
    expect(init.method).toBe('POST');
    expect(JSON.parse(init.body)).toEqual({ name: 'my_copy' });
  });

  it('checks an edited site and reads the asset defaults', async () => {
    const fetchMock = stubFetch(200, { stale_event_scenarios: [] });
    await expect(powerflowApi.checkSite('my site', { schema_version: 1 })).resolves.toEqual({ stale_event_scenarios: [] });
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/powerflow-api/sites/my%20site/check');
    expect(init.method).toBe('POST');
    expect(JSON.parse(init.body)).toEqual({ schema_version: 1 });
    await powerflowApi.getAssetDefaults('2bess_1pv');
    expect(fetchMock.mock.calls[1][0]).toBe('/powerflow-api/sites/2bess_1pv/asset-defaults');
    await powerflowApi.getDefaultConfig('2bess_1pv');
    expect(fetchMock.mock.calls[2][0]).toBe('/powerflow-api/sites/2bess_1pv/default-config');
  });

  it('sends a BESS setpoint as a JSON PUT', async () => {
    const fetchMock = stubFetch(200, { clamped: false, flags: [], accepted: {}, requested: {}, asset_id: 'bess1', asset_type: 'bess' });
    await powerflowApi.setBess('bess1', { p_kw: 1500, mode: 'pq' });
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/powerflow-api/assets/bess/bess1/setpoint');
    expect(init.method).toBe('PUT');
    expect(JSON.parse(init.body)).toEqual({ p_kw: 1500, mode: 'pq' });
  });

  it('reads and sets auto dispatch', async () => {
    const fetchMock = stubFetch(200, { enabled: false, power_pct: null, bess: [] });
    await powerflowApi.getAutoDispatch();
    await powerflowApi.setAutoDispatch({ enabled: true, power_pct: 40, defaults: { rest_s: 60 }, bess: { bess2: { included: false } } });
    expect(fetchMock.mock.calls[0][0]).toBe('/powerflow-api/sim/auto-dispatch');
    const [url, init] = fetchMock.mock.calls[1];
    expect(url).toBe('/powerflow-api/sim/auto-dispatch');
    expect(init.method).toBe('PUT');
    expect(JSON.parse(init.body)).toEqual({ enabled: true, power_pct: 40, defaults: { rest_s: 60 }, bess: { bess2: { included: false } } });
  });

  it('lists, reads and applies run presets (null = manual)', async () => {
    const fetchMock = stubFetch(200, { name: null });
    await powerflowApi.listRunPresets();
    await powerflowApi.getRunPreset();
    await powerflowApi.setRunPreset({ name: 'gentle_cycling' });
    await powerflowApi.setRunPreset({ name: null });
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      '/powerflow-api/sim/run-presets',
      '/powerflow-api/sim/run-preset',
      '/powerflow-api/sim/run-preset',
      '/powerflow-api/sim/run-preset',
    ]);
    const [, applied] = fetchMock.mock.calls[2];
    expect(applied.method).toBe('PUT');
    expect(JSON.parse(applied.body)).toEqual({ name: 'gentle_cycling' });
    expect(JSON.parse(fetchMock.mock.calls[3][1].body)).toEqual({ name: null });
  });

  it('reads and sets random events', async () => {
    const fetchMock = stubFetch(200, { enabled: false, events_per_day: null, scenarios: [], upcoming: [], started: 0, skipped: 0 });
    await powerflowApi.getRandomEvents();
    await powerflowApi.setRandomEvents({ enabled: true, events_per_day: 4 });
    const [url, init] = fetchMock.mock.calls[1];
    expect(fetchMock.mock.calls[0][0]).toBe('/powerflow-api/sim/random-events');
    expect(url).toBe('/powerflow-api/sim/random-events');
    expect(init.method).toBe('PUT');
    expect(JSON.parse(init.body)).toEqual({ enabled: true, events_per_day: 4 });
  });

  it('reads the config the engine is simulating', async () => {
    const fetchMock = stubFetch(200, { schema_version: 1 });
    await powerflowApi.getActiveConfig();
    expect(fetchMock.mock.calls[0][0]).toBe('/powerflow-api/config');
  });

  it('sets a BESS battery override as a JSON PUT', async () => {
    const fetchMock = stubFetch(200, { asset_id: 'bess 1', soc_pct: 10, round_trip_efficiency_pct: null, eta_charge: 0.95, eta_discharge: 0.95 });
    await powerflowApi.setBessBattery('bess 1', { soc_pct: 10, round_trip_efficiency_pct: null });
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/powerflow-api/assets/bess/bess%201/battery');
    expect(init.method).toBe('PUT');
    expect(JSON.parse(init.body)).toEqual({ soc_pct: 10, round_trip_efficiency_pct: null });
  });

  it('reads the fault cause catalog', async () => {
    const fetchMock = stubFetch(200, []);
    await powerflowApi.getFaultCauses();
    expect(fetchMock.mock.calls[0][0]).toBe('/powerflow-api/sim/fault-causes');
  });

  it('resets alarms through the setpoint (AlmRst = 1)', async () => {
    const fetchMock = stubFetch(200, { alarms_reset: ['trip'] });
    await powerflowApi.resetAlarms('pv', 'pv 1');
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/powerflow-api/assets/pv/pv%201/setpoint');
    expect(init.method).toBe('PUT');
    expect(JSON.parse(init.body)).toEqual({ alarm_reset: true });
  });

  it('passes the step count as a query parameter', async () => {
    const fetchMock = stubFetch(200, {});
    await powerflowApi.step(5);
    expect(fetchMock.mock.calls[0][0]).toBe('/powerflow-api/sim/step?count=5');
  });

  it('returns a profile CSV as text', async () => {
    stubFetch(200, 'timestamp,p_kw\n2026-06-21T00:00:00Z,500\n', 'text/csv');
    await expect(powerflowApi.getProfileCsv('load', 'typical')).resolves.toContain('timestamp,p_kw');
  });

  it('throws the error body (409 with a detail)', async () => {
    stubFetch(409, { detail: 'stop the simulation first' });
    await expect(powerflowApi.activateSite('a')).rejects.toMatchObject({ detail: 'stop the simulation first', status: 409 });
  });
});
