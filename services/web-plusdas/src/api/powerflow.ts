import type {
  AssetDefaults,
  AssetsResponse,
  AutoDispatchReport,
  AutoDispatchRequest,
  RandomEventsReport,
  RandomEventsRequest,
  RunPreset,
  RunPresetRequest,
  RunPresetStatus,
  BessAssetResponse,
  BessBatteryRequest,
  BessBatteryState,
  BessSetpointRequest,
  ConditionChange,
  ConditionsReport,
  DeviceHistory,
  DeviceKind,
  DevicesSnapshot,
  EngineStatus,
  EventScenario,
  EventScenarioSummary,
  FaultAssetType,
  FaultCauseInfo,
  ModbusRegistersResponse,
  ProfileFolder,
  ProfileScenarios,
  PvAssetResponse,
  PvSetpointRequest,
  SetpointResult,
  SiteConfig,
  SiteEditCheck,
  SiteList,
  Snapshot,
} from './types/powerflow';
import { powerflowClient as api } from './client';

const site = (name: string) => `/sites/${encodeURIComponent(name)}`;

// The powerflow simulator (same-origin /powerflow-api, forwarded to powerflow's /api).
export const powerflowApi = {
  // -- simulation engine -----------------------------------------------------------------------
  getStatus: () => api.get<EngineStatus>('/sim/status'),
  // `at` (ISO time) schedules the start; omitted = now.
  start: (at?: string) => api.post<EngineStatus>('/sim/start', at ? { at } : {}),
  setSpeed: (speed: number) => api.put<EngineStatus>('/sim/speed', { speed }),
  pause: () => api.post<EngineStatus>('/sim/pause', {}),
  stop: () => api.post<EngineStatus>('/sim/stop', {}),
  reset: () => api.post<EngineStatus>('/sim/reset', {}),
  // Manual stepping: only for a site in test mode, and only while not running.
  step: (count: number) => api.post<unknown>(`/sim/step?count=${count}`, {}),

  // -- injected conditions and event scenarios -------------------------------------------------
  getConditions: () => api.get<ConditionsReport>('/sim/conditions'),
  applyCondition: (change: ConditionChange) => api.post<ConditionsReport>('/sim/conditions', change),
  clearConditions: () => api.post<ConditionsReport>('/sim/conditions/clear', {}),
  // The fault cause catalog: per asset type, each cause's severity, alarm bits and derate.
  getFaultCauses: () => api.get<FaultCauseInfo[]>('/sim/fault-causes'),
  // `atStep`: the engine step that is the scenario's step 1 (omitted = the next step). Several
  // scenarios can be scheduled or playing at once.
  startEventScenario: (name: string, atStep?: number) =>
    api.post<ConditionsReport>('/sim/event-scenario/start', atStep == null ? { name } : { name, at_step: atStep }),
  // `name` omitted = stop every run.
  stopEventScenario: (name?: string) => api.post<ConditionsReport>('/sim/event-scenario/stop', name ? { name } : {}),
  listEventScenarios: (siteName: string) => api.get<EventScenarioSummary[]>(`${site(siteName)}/event-scenarios`),
  getEventScenario: (siteName: string, name: string) =>
    api.get<EventScenario>(`${site(siteName)}/event-scenarios/${encodeURIComponent(name)}`),
  saveEventScenario: (siteName: string, name: string, scenario: EventScenario) =>
    api.put<EventScenario>(`${site(siteName)}/event-scenarios/${encodeURIComponent(name)}`, scenario),
  deleteEventScenario: (siteName: string, name: string) =>
    api.delete(`${site(siteName)}/event-scenarios/${encodeURIComponent(name)}`),

  // -- auto dispatch ---------------------------------------------------------------------------
  // On: each included BESS cycles inside its SOC window at discharge_pct / charge_pct % of its
  // rating (site-wide defaults, per-BESS overrides), and its setpoint writes are refused (409). Off: back to idle.
  // A reset turns it off.
  getAutoDispatch: () => api.get<AutoDispatchReport>('/sim/auto-dispatch'),
  setAutoDispatch: (request: AutoDispatchRequest) => api.put<AutoDispatchReport>('/sim/auto-dispatch', request),

  // -- run modes -------------------------------------------------------------------------------
  // A run preset: each BESS jumps to a random SOC in its range at its efficiency, then auto
  // dispatch starts with its settings. name null = manual (nothing changes). A change to auto
  // dispatch or a battery by hand, activate and reset all return to manual.
  listRunPresets: () => api.get<RunPreset[]>('/sim/run-presets'),
  getRunPreset: () => api.get<RunPresetStatus>('/sim/run-preset'),
  setRunPreset: (request: RunPresetRequest) => api.put<RunPresetStatus>('/sim/run-preset', request),
  // Random events: events_per_day of the site's event scenarios start at random times each sim
  // day (a still-running one is skipped). Activate and reset turn it off.
  getRandomEvents: () => api.get<RandomEventsReport>('/sim/random-events'),
  setRandomEvents: (request: RandomEventsRequest) => api.put<RandomEventsReport>('/sim/random-events', request),

  // -- sites -----------------------------------------------------------------------------------
  listSites: () => api.get<SiteList>('/sites'),
  getSite: (name: string) => api.get<SiteConfig>(site(name)),
  // Replaces the whole stored config (the active site needs the simulation stopped).
  saveSite: (name: string, config: SiteConfig) => api.put<SiteConfig>(site(name), config),
  deleteSite: (name: string) => api.delete(site(name)),
  // Copies a stored site's config (not its event scenarios) under a new name; 409 if it's taken.
  duplicateSite: (name: string, newName: string) => api.post<SiteConfig>(`${site(name)}/duplicate`, { name: newName }),
  // Validates an edited config without saving it (422 like a save would) and lists the site's
  // event scenarios the edit would make stale. Saving is never blocked by them.
  checkSite: (name: string, config: SiteConfig) => api.post<SiteEditCheck>(`${site(name)}/check`, config),
  // Ratings and a free id / Modbus slot for a new BESS, PV, load, collector or meter on the stored site.
  getAssetDefaults: (name: string) => api.get<AssetDefaults>(`${site(name)}/asset-defaults`),
  // A default site's shipped config (404 for a custom site): saving it resets the site.
  getDefaultConfig: (name: string) => api.get<SiteConfig>(`${site(name)}/default-config`),
  // The config the engine is simulating now (the active site as loaded).
  getActiveConfig: () => api.get<SiteConfig>('/config'),
  // Loads a stored site into the engine (simulation must be stopped) and restarts the interfaces.
  activateSite: (name: string) => api.post<SiteConfig>(`${site(name)}/activate`, {}),

  // -- profile scenarios (view only) -----------------------------------------------------------
  listProfiles: () => api.get<ProfileScenarios>('/profiles'),
  getProfileCsv: (folder: ProfileFolder, scenario: string) =>
    api.getText(`/profiles/${folder}/${encodeURIComponent(scenario)}`),

  // -- measurements of the active site ---------------------------------------------------------
  // The native snapshot (powerflow's names, kW, 0-based codes).
  getLatestSnapshot: () => api.get<Snapshot>('/measurements/latest'),
  // The PAE point-standard view: every device's standard points (SI units, standard codes).
  listDevices: () => api.get<DevicesSnapshot>('/devices'),
  getDeviceHistory: (kind: DeviceKind, assetId: string, points: string[]) => {
    const query = new URLSearchParams(points.map((point) => ['points', point]));
    return api.get<DeviceHistory>(`/devices/${kind}/${encodeURIComponent(assetId)}/history?${query}`);
  },

  // -- Modbus (view only) ----------------------------------------------------------------------
  getModbusRegisters: () => api.get<ModbusRegistersResponse>('/modbus/registers'),

  // -- assets of the active site and their setpoints -------------------------------------------
  getAssets: () => api.get<AssetsResponse>('/assets'),
  getBess: (id: string) => api.get<BessAssetResponse>(`/assets/bess/${encodeURIComponent(id)}`),
  getPv: (id: string) => api.get<PvAssetResponse>(`/assets/pv/${encodeURIComponent(id)}`),
  setBess: (id: string, request: BessSetpointRequest) =>
    api.put<SetpointResult>(`/assets/bess/${encodeURIComponent(id)}/setpoint`, request),
  // Set the SOC now and/or the round-trip efficiency (null = the site config's; every BESS is back
  // at 100 % after an activate or reset). Allowed while auto dispatch drives the BESS.
  setBessBattery: (id: string, request: BessBatteryRequest) =>
    api.put<BessBatteryState>(`/assets/bess/${encodeURIComponent(id)}/battery`, request),
  setPv: (id: string, request: PvSetpointRequest) =>
    api.put<SetpointResult>(`/assets/pv/${encodeURIComponent(id)}/setpoint`, request),
  // Alarm reset (AlmRst = 1): clears the asset's latched faults; a cause still injected stays.
  resetAlarms: (assetType: FaultAssetType, id: string) =>
    api.put<SetpointResult>(`/assets/${assetType}/${encodeURIComponent(id)}/setpoint`, { alarm_reset: true }),
};
