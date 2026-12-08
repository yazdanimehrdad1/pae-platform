import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { devicesApi } from "@/api/devices";
import { getErrorMessage } from "@/api/client";
import type { Device, DeviceCreateRequest, PvArrayConfigRequest } from "@/api/types/devices";
import { toast } from "@/shared/hooks/useToast";
import { pvArrayKey, savePvArray, useDevicePvArray } from "@/features/sites/hooks/useDevicePvArray";

export const deviceRecordKey = (siteId: string | undefined, deviceId: number) => ["device-record", siteId, deviceId];

/** The device's record in backend-ot (with its points and scan ranges), its PV array while the
 * edit dialog is open (`loadPvArray`), and saving both from that dialog. */
export function useDeviceRecord(siteId: string | undefined, device: Device | undefined, { loadPvArray }: { loadPvArray: boolean }) {
  const queryClient = useQueryClient();
  const deviceId = device ? Number(device.id) : NaN;
  const recordKey = deviceRecordKey(siteId, deviceId);

  const { data: liveDevice } = useQuery({
    queryKey: recordKey,
    queryFn: () => devicesApi.getRecord(siteId!, deviceId),
    enabled: !!siteId && !!device && Number.isFinite(deviceId),
  });

  const { data: pvArray } = useDevicePvArray(siteId, liveDevice, loadPvArray);

  const updateDeviceMutation = useMutation({
    mutationFn: (payload: DeviceCreateRequest) => devicesApi.update(siteId!, deviceId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: recordKey });
      queryClient.invalidateQueries({ queryKey: ["site-devices"] });
      toast({ title: "Device updated" });
    },
    onError: (error) => toast({ title: "Failed to update device", description: getErrorMessage(error), variant: "destructive" }),
  });

  const saveDevice = async (payload: DeviceCreateRequest, pvArrayRequest: PvArrayConfigRequest | null) => {
    await updateDeviceMutation.mutateAsync(payload);
    try {
      await savePvArray(siteId!, deviceId, pvArrayRequest, pvArray);
    } catch (error) {
      toast({ title: "Device saved, but its PV array was not", description: getErrorMessage(error), variant: "destructive" });
      throw error;
    } finally {
      queryClient.invalidateQueries({ queryKey: pvArrayKey(siteId!, deviceId) });
    }
  };

  return { deviceId, liveDevice, pvArray, saveDevice };
}
