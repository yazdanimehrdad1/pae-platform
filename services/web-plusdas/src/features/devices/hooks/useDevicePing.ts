import { useState } from "react";
import { devicesApi } from "@/api/devices";
import type { PingResult } from "@/api/types/devices";

/** Pinging the device on request: both probes' result, or an error. */
export function useDevicePing(siteId: string | undefined, deviceId: string | undefined) {
  const [pingResult, setPingResult] = useState<PingResult | null>(null);
  const [isPinging, setIsPinging] = useState(false);
  const [pingError, setPingError] = useState<string | null>(null);

  const ping = async () => {
    if (!deviceId || !siteId) return;
    setIsPinging(true);
    setPingResult(null);
    setPingError(null);
    try {
      setPingResult(await devicesApi.ping(siteId, deviceId));
    } catch {
      setPingError("Ping request failed");
    } finally {
      setIsPinging(false);
    }
  };

  return { pingResult, isPinging, pingError, ping };
}
