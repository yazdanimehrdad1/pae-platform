import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { powerflowApi } from "@/api";
import { getErrorMessage } from "@/api/client";
import type { DeviceReadings, RunState, SiteConfig } from "@/api/types/powerflow";
import { SIMULATION_HISTORY_POLL_MS, SIMULATION_STATUS_POLL_MS } from "@/shared/config/polling";
import { toast } from "@/shared/hooks/useToast";

// React Query keys and reads for the Simulation page. Everything powerflow-side lives under
// the "powerflow" prefix, so a mutation can refresh it all with one invalidate.
export const powerflowKeys = {
  all: ["powerflow"] as const,
  status: ["powerflow", "status"] as const,
  sites: ["powerflow", "sites"] as const,
  site: (name: string) => ["powerflow", "site", name] as const,
  assetDefaults: (name: string) => ["powerflow", "asset-defaults", name] as const,
  activeConfig: ["powerflow", "active-config"] as const,
  profiles: ["powerflow", "profiles"] as const,
  profileCsv: (folder: string, scenario: string) => ["powerflow", "profile", folder, scenario] as const,
  assets: ["powerflow", "assets"] as const,
  modbusRegisters: ["powerflow", "modbus-registers"] as const,
  conditions: ["powerflow", "conditions"] as const,
  faultCauses: ["powerflow", "fault-causes"] as const,
  autoDispatch: ["powerflow", "auto-dispatch"] as const,
  runPresets: ["powerflow", "run-presets"] as const,
  runPreset: ["powerflow", "run-preset"] as const,
  randomEvents: ["powerflow", "random-events"] as const,
  bessBattery: (ids: string[]) => ["powerflow", "bess-battery", ...ids] as const,
  devices: ["powerflow", "devices"] as const,
  deviceHistory: (device: string, points: string[]) => ["powerflow", "device-history", device, ...points] as const,
  snapshot: ["powerflow", "snapshot"] as const,
  eventScenarios: (site: string) => ["powerflow", "event-scenarios", site] as const,
};

export function useSimStatus() {
  return useQuery({
    queryKey: powerflowKeys.status,
    queryFn: powerflowApi.getStatus,
    refetchInterval: SIMULATION_STATUS_POLL_MS,
    retry: false,
  });
}

export function useSites() {
  return useQuery({ queryKey: powerflowKeys.sites, queryFn: powerflowApi.listSites, retry: false });
}

export function useSite(name: string | undefined) {
  return useQuery({
    queryKey: powerflowKeys.site(name ?? ""),
    queryFn: () => powerflowApi.getSite(name as string),
    enabled: Boolean(name),
    retry: false,
  });
}

export function useProfiles() {
  return useQuery({ queryKey: powerflowKeys.profiles, queryFn: powerflowApi.listProfiles, retry: false });
}

/** Refresh everything powerflow-side after a change (site switch, save, delete, ...). */
export function useRefreshPowerflow() {
  const queryClient = useQueryClient();
  return () => queryClient.invalidateQueries({ queryKey: powerflowKeys.all });
}

/** The config the engine is simulating now: what the run really uses. */
export function useActiveConfig(enabled = true) {
  return useQuery({ queryKey: powerflowKeys.activeConfig, queryFn: powerflowApi.getActiveConfig, enabled, retry: false });
}

export interface SaveSiteVariables {
  config: SiteConfig;
  // The active site while it runs: powerflow refuses the save until the simulation is stopped.
  stopFirst?: boolean;
  // Start again after the save (which reloads and resets the active site).
  restart?: boolean;
}

/** Save a stored site's full config. Saving the active site reloads it and resets the run. */
export function useSaveSite(siteName: string, isActive: boolean) {
  const refresh = useRefreshPowerflow();
  return useMutation({
    mutationFn: async ({ config, stopFirst, restart }: SaveSiteVariables) => {
      if (stopFirst) await powerflowApi.stop();
      const saved = await powerflowApi.saveSite(siteName, config);
      if (restart) await powerflowApi.start();
      return saved;
    },
    onSuccess: (_saved, { restart }) => {
      refresh();
      toast({
        title: `Saved ${siteName}`,
        description: isActive
          ? `The active site was reloaded and the simulation reset${restart ? " and started again" : ""}.`
          : "It takes effect when the site is activated.",
      });
    },
  });
}

/** powerflow's starting values for an item added to a stored site (ratings, a free id and slot). */
export function useAssetDefaults(name: string | undefined) {
  return useQuery({
    queryKey: powerflowKeys.assetDefaults(name ?? ""),
    queryFn: () => powerflowApi.getAssetDefaults(name as string),
    enabled: Boolean(name),
    retry: false,
  });
}

/** Copy a stored site's config under a new name (a custom site; its event scenarios stay behind). */
export function useDuplicateSite(onDone?: (name: string) => void) {
  const refresh = useRefreshPowerflow();
  return useMutation({
    mutationFn: ({ source, name }: { source: string; name: string }) => powerflowApi.duplicateSite(source, name),
    onSuccess: (_config, { source, name }) => {
      refresh();
      toast({ title: `Created ${name}`, description: `A copy of ${source}'s config. Its event scenarios weren't copied.` });
      onDone?.(name);
    },
  });
}

/** Activate a stored site; powerflow needs the simulation stopped, so stop it first. */
export function useActivateSite(onDone?: (name: string) => void) {
  const refresh = useRefreshPowerflow();
  return useMutation({
    mutationFn: async ({ name, state }: { name: string; state: RunState | undefined }) => {
      if (state && state !== "stopped") await powerflowApi.stop();
      return powerflowApi.activateSite(name);
    },
    onSuccess: (_config, { name }) => {
      refresh();
      toast({ title: `Activated ${name}`, description: "The simulation is stopped: press Start to run it." });
      onDone?.(name);
    },
    onError: (error) =>
      toast({ title: "Activating the site failed", description: getErrorMessage(error), variant: "destructive" }),
  });
}

/** The injected conditions of the active site (polled like the status while shown). */
export function useConditions(enabled = true) {
  return useQuery({
    queryKey: powerflowKeys.conditions,
    queryFn: powerflowApi.getConditions,
    enabled,
    refetchInterval: SIMULATION_STATUS_POLL_MS,
    retry: false,
  });
}

/** Auto dispatch of the active site: on/off, power and each BESS's direction (polled while shown). */
export function useAutoDispatch(enabled = true) {
  return useQuery({
    queryKey: powerflowKeys.autoDispatch,
    queryFn: powerflowApi.getAutoDispatch,
    enabled,
    refetchInterval: SIMULATION_STATUS_POLL_MS,
    retry: false,
  });
}

/** The run presets powerflow offers (they don't change while it runs). */
export function useRunPresets() {
  return useQuery({ queryKey: powerflowKeys.runPresets, queryFn: powerflowApi.listRunPresets, staleTime: Infinity, retry: false });
}

/** The run preset in effect, null = manual (polled while shown: a change by hand ends it). */
export function useRunPreset(enabled = true) {
  return useQuery({
    queryKey: powerflowKeys.runPreset,
    queryFn: powerflowApi.getRunPreset,
    enabled,
    refetchInterval: SIMULATION_STATUS_POLL_MS,
    retry: false,
  });
}

/** Random events of the active site: on/off, what they draw from and the day's plan (polled while shown). */
export function useRandomEvents(enabled = true) {
  return useQuery({
    queryKey: powerflowKeys.randomEvents,
    queryFn: powerflowApi.getRandomEvents,
    enabled,
    refetchInterval: SIMULATION_STATUS_POLL_MS,
    retry: false,
  });
}

/** Each BESS's SOC and efficiency in effect (polled while shown). */
export function useBessBatteries(ids: string[], enabled = true) {
  return useQuery({
    queryKey: powerflowKeys.bessBattery(ids),
    queryFn: async () => {
      const assets = await Promise.all(ids.map((id) => powerflowApi.getBess(id)));
      return assets.map((asset) => asset.battery);
    },
    enabled: enabled && ids.length > 0,
    refetchInterval: SIMULATION_STATUS_POLL_MS,
    retry: false,
  });
}

/** The fault cause catalog (fixed for a powerflow version, so fetched once). */
export function useFaultCauses() {
  return useQuery({
    queryKey: powerflowKeys.faultCauses,
    queryFn: powerflowApi.getFaultCauses,
    staleTime: Infinity,
    retry: false,
  });
}

export function useEventScenarios(site: string | undefined) {
  return useQuery({
    queryKey: powerflowKeys.eventScenarios(site ?? ""),
    queryFn: () => powerflowApi.listEventScenarios(site as string),
    enabled: Boolean(site),
    retry: false,
  });
}

/** Run one powerflow call, then refresh everything; a failure is a toast titled `failureTitle`. */
export function usePowerflowCommand(failureTitle: string) {
  const refresh = useRefreshPowerflow();
  return useMutation({
    mutationFn: (action: () => Promise<unknown>) => action(),
    onSuccess: () => refresh(),
    onError: (error) => toast({ title: failureTitle, description: getErrorMessage(error), variant: "destructive" }),
  });
}

/** Every device's standard points from the latest snapshot (polled while shown). */
export function useDevices(enabled: boolean) {
  return useQuery({
    queryKey: powerflowKeys.devices,
    queryFn: powerflowApi.listDevices,
    enabled,
    refetchInterval: SIMULATION_STATUS_POLL_MS,
    retry: false,
  });
}

/** The Modbus server's register layout for the active site. */
export function useModbusRegisters(enabled = true) {
  return useQuery({ queryKey: powerflowKeys.modbusRegisters, queryFn: powerflowApi.getModbusRegisters, enabled, retry: false });
}

/** The chosen points of one device over the in-memory history (polled while shown). */
export function useDeviceHistory(device: DeviceReadings | undefined, points: string[]) {
  const label = device ? `${device.kind}.${device.asset_id}` : "";
  return useQuery({
    queryKey: powerflowKeys.deviceHistory(label, points),
    queryFn: () => powerflowApi.getDeviceHistory(device!.kind, device!.asset_id, points),
    enabled: Boolean(device) && points.length > 0,
    refetchInterval: SIMULATION_HISTORY_POLL_MS,
    retry: false,
  });
}

/** The native snapshot, fetched only while `enabled` (e.g. the raw view is open). */
export function useLatestSnapshot(enabled: boolean) {
  return useQuery({
    queryKey: powerflowKeys.snapshot,
    queryFn: powerflowApi.getLatestSnapshot,
    enabled,
    refetchInterval: SIMULATION_STATUS_POLL_MS,
    retry: false,
  });
}
