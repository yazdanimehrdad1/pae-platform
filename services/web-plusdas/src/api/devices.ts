import type {
  DeviceTypeKey,
  Device,
  DeviceRecord,
  DeviceCreateRequest,
  DeviceUpdateRequest,
  DeviceDeleteResponse,
  DevicePointsEntry,
  DeviceScanRanges,
  PingResult,
  PointGroup,
  PvArrayConfig,
  PvArrayConfigRequest,
} from './types/devices';
import { POINT_GROUP_ORDER } from './types/devices';
import type {
  DevicePoint,
  DevicePointCreateRequest,
  DevicePointUpdateRequest,
  PointsCsvImportResult,
  StandardizedPointLinkRequest,
  VirtualPointCreateRequest,
  VirtualPointUpdateRequest,
} from './types/devicePoints';
import { client, request } from './client';

const byPointName = (left: DevicePoint, right: DevicePoint) =>
  left.name.localeCompare(right.name, undefined, { numeric: true, sensitivity: 'base' });

/** A device's points by category. backend-ot always sends every list; the contract marks them
 * optional only because they have defaults. */
export function devicePointGroups(device: DeviceRecord): Record<PointGroup, DevicePoint[]> {
  return {
    standardized: device.points?.standardized ?? [],
    virtual: device.points?.virtual ?? [],
    native: device.points?.native ?? [],
  };
}

function toPointsEntry(device: DeviceRecord): DevicePointsEntry {
  const pointGroups = devicePointGroups(device);
  const groups = Object.fromEntries(
    POINT_GROUP_ORDER.map(group => [group, [...pointGroups[group]].sort(byPointName)]),
  ) as Record<PointGroup, DevicePoint[]>;
  return {
    deviceId: device.device_id,
    deviceName: device.name,
    deviceType: device.type,
    groups,
    points: POINT_GROUP_ORDER.flatMap(group => groups[group]),
  };
}

function toDevice(device: DeviceRecord): Device {
  const { standardized, native, virtual } = devicePointGroups(device);
  const points = [...standardized, ...native, ...virtual].map(point => point.name);
  return {
    id: String(device.device_id),
    name: device.name,
    type: device.type.toLowerCase() as DeviceTypeKey,
    status: 'online',
    location: device.host,
    lastUpdate: device.updated_at,
    points,
    make: device.vendor ?? '',
    model: device.model ?? '',
    serialNumber: String(device.device_id),
    commStatus: device.poll_enabled ? 'connected' : 'timeout',
    firmware: '',
    protocol: device.protocol,
    description: device.description ?? undefined,
    modbusConfig: device.protocol.toLowerCase() === 'modbus' ? {
      port: device.port,
      serverAddress: device.server_address,
      pollEnabled: device.poll_enabled,
      readFromAggregator: device.read_from_aggregator,
      addressMode: device.modbus_address_mode,
      scanRangesLocked: device.scan_ranges_locked,
      scanRanges: device.scan_ranges ? {
        holding: (device.scan_ranges.holding ?? []).map(r => ({ startIndex: r.start_index, count: r.count })),
        input: (device.scan_ranges.input ?? []).map(r => ({ startIndex: r.start_index, count: r.count })),
        coils: (device.scan_ranges.coils ?? []).map(r => ({ startIndex: r.start_index, count: r.count })),
      } : null,
    } : undefined,
  };
}

const pvArrayPath = (siteId: string, deviceId: number) =>
  `/devices/site/${siteId}/devices/${deviceId}/pv-array`;

export const devicesApi = {
  getBySite: async (siteId: string): Promise<Device[]> => {
    try {
      const data = await client.get<DeviceRecord[]>(`/devices/site/${siteId}/devices`);
      return data.map(toDevice);
    } catch (error: unknown) {
      const apiError = error as { detail?: string };
      if (apiError?.detail?.toLowerCase().startsWith('no devices found')) return [];
      throw error;
    }
  },

  ping: (siteId: string, deviceId: string): Promise<PingResult> =>
    client.get(`/healthz/site/${siteId}/device/${deviceId}`),

  getBySiteWithPoints: async (siteId: string): Promise<DevicePointsEntry[]> => {
    try {
      const data = await client.get<DeviceRecord[]>(`/devices/site/${siteId}/devices`);
      return data.map(toPointsEntry);
    } catch (error: unknown) {
      const apiError = error as { detail?: string };
      if (apiError?.detail?.toLowerCase().startsWith('no devices found')) return [];
      throw error;
    }
  },

  /** The site's devices with their points, soft-deleted devices and points included: only for
   * naming what was deleted (never to offer it for picking). */
  getBySiteWithPointsIncludingDeleted: async (siteId: string): Promise<DevicePointsEntry[]> =>
    (await devicesApi.list(siteId)).map(toPointsEntry),

  /** The site's active devices as backend-ot sends them, with their points. */
  getRecords: async (siteId: string): Promise<DeviceRecord[]> => {
    try {
      return await client.get<DeviceRecord[]>(`/devices/site/${siteId}/devices`);
    } catch (error: unknown) {
      const apiError = error as { detail?: string };
      if (apiError?.detail?.toLowerCase().startsWith('no devices found')) return [];
      throw error;
    }
  },

  list: async (siteId: string): Promise<DeviceRecord[]> => {
    try {
      return await client.get<DeviceRecord[]>(`/devices/site/${siteId}/devices?include_deleted=true`);
    } catch (error: unknown) {
      const apiError = error as { detail?: string };
      if (apiError?.detail?.toLowerCase().startsWith('no devices found')) return [];
      throw error;
    }
  },

  create: (siteId: string, payload: DeviceCreateRequest): Promise<DeviceRecord> =>
    client.post(`/devices/site/${siteId}/devices`, payload),

  update: (siteId: string, deviceId: number, payload: DeviceUpdateRequest): Promise<DeviceRecord> =>
    client.put(`/devices/site/${siteId}/devices/${deviceId}`, payload),

  remove: (siteId: string, deviceId: number, opts: { mode: 'soft' | 'hard'; confirm?: boolean }): Promise<DeviceDeleteResponse> => {
    const params = new URLSearchParams({ mode: opts.mode, confirm: String(opts.confirm ?? false) });
    return request<DeviceDeleteResponse>(`/devices/site/${siteId}/devices/${deviceId}?${params}`, { method: 'DELETE' });
  },

  restore: (siteId: string, deviceId: number): Promise<DeviceRecord> =>
    client.post(`/devices/site/${siteId}/devices/${deviceId}/restore`, {}),

  getRecord: (siteId: string, deviceId: number): Promise<DeviceRecord> =>
    client.get(`/devices/site/${siteId}/devices/${deviceId}?include_deleted=true`),

  setScanRanges: (siteId: string, deviceId: number, ranges: DeviceScanRanges): Promise<DeviceScanRanges> =>
    client.put(`/device-points/site/${siteId}/device/${deviceId}/scan-ranges`, ranges),

  resetScanRanges: (siteId: string, deviceId: number): Promise<DeviceScanRanges> =>
    request<DeviceScanRanges>(`/device-points/site/${siteId}/device/${deviceId}/scan-ranges`, { method: 'DELETE' }),

  /** The PV arrays of the site's active PV/INVERTER devices (what the PV forecast covers). */
  getSitePvArrays: (siteId: string): Promise<PvArrayConfig[]> =>
    client.get(`/sites/${siteId}/pv-arrays`),

  /** The device's PV array config; null when it has none (404 NotFoundError). */
  getPvArray: async (siteId: string, deviceId: number): Promise<PvArrayConfig | null> => {
    try {
      return await client.get<PvArrayConfig>(pvArrayPath(siteId, deviceId));
    } catch (error: unknown) {
      const detail = (error as { detail?: { error?: string } })?.detail;
      if (detail && typeof detail === 'object' && detail.error === 'NotFoundError') return null;
      throw error;
    }
  },

  /** Create or replace the device's PV array config (PV and INVERTER devices only). */
  putPvArray: (siteId: string, deviceId: number, payload: PvArrayConfigRequest): Promise<PvArrayConfig> =>
    client.put(pvArrayPath(siteId, deviceId), payload),

  deletePvArray: (siteId: string, deviceId: number): Promise<void> =>
    client.delete(pvArrayPath(siteId, deviceId)),

  getPoints: (siteId: string, deviceId: number, opts?: { include_deleted?: boolean }): Promise<DevicePoint[]> => {
    const params = new URLSearchParams();
    if (opts?.include_deleted) params.set('include_deleted', 'true');
    return client.get(`/device-points/site/${siteId}/device/${deviceId}?${params}`);
  },

  createPoint: (siteId: string, deviceId: number, payload: DevicePointCreateRequest): Promise<DevicePoint[]> =>
    client.put(`/device-points/site/${siteId}/device/${deviceId}/bulk`, { points: [payload] }),

  bulkUpsertPoints: (siteId: string, deviceId: number, payloads: DevicePointCreateRequest[]): Promise<DevicePoint[]> =>
    client.put(`/device-points/site/${siteId}/device/${deviceId}/bulk`, { points: payloads }),

  updatePoint: (siteId: string, deviceId: number, pointId: number, payload: DevicePointUpdateRequest): Promise<DevicePoint> =>
    client.put(`/device-points/site/${siteId}/device/${deviceId}/${pointId}`, payload),

  deletePoints: (siteId: string, deviceId: number, pointIds: number[], opts: { mode: 'soft' | 'hard'; confirm?: boolean }): Promise<DevicePoint[]> => {
    // point_ids is an integer array in the contract: repeat the parameter (?point_ids=1&point_ids=2).
    // A comma-joined value is rejected with 422 for more than one id.
    const params = new URLSearchParams({ mode: opts.mode, confirm: String(opts.confirm ?? false) });
    for (const pointId of pointIds) params.append('point_ids', String(pointId));
    return request<DevicePoint[]>(`/device-points/site/${siteId}/device/${deviceId}?${params}`, { method: 'DELETE' });
  },

  // CSV of a device's NATIVE points: the empty template, the export, and the import. The import is a
  // dry run unless dryRun is false (then nothing is written while the file has problems: 400).
  pointsCsvTemplate: (): Promise<string> => client.getText('/device-points/csv-template'),

  exportPointsCsv: (siteId: string, deviceId: number): Promise<string> =>
    client.getText(`/device-points/site/${siteId}/device/${deviceId}/csv`),

  importPointsCsv: (
    siteId: string,
    deviceId: number,
    csv: string,
    opts: { dryRun: boolean; deleteMissing: boolean },
  ): Promise<PointsCsvImportResult> => {
    const params = new URLSearchParams({ dry_run: String(opts.dryRun), delete_missing: String(opts.deleteMissing) });
    return client.postText(`/device-points/site/${siteId}/device/${deviceId}/csv-import?${params}`, csv);
  },

  restorePoint: (siteId: string, deviceId: number, pointId: number): Promise<DevicePoint> =>
    client.post(`/device-points/site/${siteId}/device/${deviceId}/${pointId}/restore`, {}),

  createVirtualPoint: (siteId: string, deviceId: number, payload: VirtualPointCreateRequest): Promise<DevicePoint> =>
    client.post(`/device-points/site/${siteId}/device/${deviceId}/virtual`, payload),

  updateVirtualPoint: (siteId: string, deviceId: number, pointId: number, payload: VirtualPointUpdateRequest): Promise<DevicePoint> =>
    client.put(`/device-points/site/${siteId}/device/${deviceId}/virtual/${pointId}`, payload),

  /** Make a STANDARDIZED point show a NATIVE point's readings (x scale_factor, in unit); replaces any link. */
  linkPoint: (siteId: string, deviceId: number, pointId: number, payload: StandardizedPointLinkRequest): Promise<DevicePoint> =>
    client.put(`/device-points/site/${siteId}/device/${deviceId}/${pointId}/link`, payload),

  /** Unlink a STANDARDIZED point: it is an empty placeholder again. */
  unlinkPoint: (siteId: string, deviceId: number, pointId: number): Promise<DevicePoint> =>
    request<DevicePoint>(`/device-points/site/${siteId}/device/${deviceId}/${pointId}/link`, { method: 'DELETE' }),
};
