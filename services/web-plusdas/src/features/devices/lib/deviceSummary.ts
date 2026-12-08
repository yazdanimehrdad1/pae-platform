import { devicePointGroups } from "@/api/devices";
import type { Device, DeviceRecord } from "@/api/types/devices";

// What the Device details page shows about a device: backend-ot's record once it has loaded,
// the device the Devices page passed in until then.

export interface DeviceSummary {
  name: string;
  make: string;
  model: string;
  isModbus: boolean;
  /** Metadata card sections, label → value, in display order. */
  sections: Record<string, Record<string, string>>;
}

export function deviceSummary(device: Device, liveDevice: DeviceRecord | undefined): DeviceSummary {
  const isModbus = (liveDevice?.protocol ?? device.protocol)?.toLowerCase() === "modbus";
  const name = liveDevice?.name ?? device.name ?? "";
  const make = liveDevice?.vendor ?? device.make ?? "";
  const model = liveDevice?.model ?? device.model ?? "";
  const type = liveDevice?.type ?? device.type ?? "";
  const protocol = liveDevice?.protocol ?? device.protocol ?? "";
  const host = liveDevice?.host ?? device.location ?? "";
  const description = liveDevice?.description ?? device.description ?? "";
  const pollEnabled = liveDevice ? liveDevice.poll_enabled : device.modbusConfig?.pollEnabled;
  const readFromAggregator = liveDevice ? liveDevice.read_from_aggregator : device.modbusConfig?.readFromAggregator;
  const commStatus = liveDevice ? (liveDevice.poll_enabled ? "connected" : "timeout") : (device.commStatus ?? "");
  const updatedAt = liveDevice?.updated_at ?? device.lastUpdate ?? "";
  const pointsCount = liveDevice
    ? Object.values(devicePointGroups(liveDevice)).reduce((total, points) => total + points.length, 0)
    : (device.points.length ?? 0);

  return {
    name,
    make,
    model,
    isModbus,
    sections: {
      Status: {
        "Last Update": updatedAt,
        "Firmware": device.firmware || "—",
        "Points": String(pointsCount),
        "Description": description || "—",
      },
      Identification: {
        "Device ID": device.id,
        "Name": name,
        "Make": make,
        "Model": model,
        "Serial Number": device.serialNumber,
        "Type": type,
      },
      Connectivity: {
        "Protocol": protocol || "—",
        "Device IP": host,
        "Communication": commStatus,
        ...(isModbus ? {
          "Read Source": readFromAggregator ? "Aggregator" : "Device IP (direct)",
          "Port": String(liveDevice?.port ?? device.modbusConfig?.port ?? ""),
          "Server Address": String(liveDevice?.server_address ?? device.modbusConfig?.serverAddress ?? ""),
          "Address Mode": liveDevice?.modbus_address_mode ?? device.modbusConfig?.addressMode ?? "",
          "Poll Enabled": pollEnabled ? "Yes" : "No",
          "Scan Ranges Locked": (liveDevice ? liveDevice.scan_ranges_locked : device.modbusConfig?.scanRangesLocked) ? "Yes" : "No",
        } : {}),
      },
    },
  };
}
