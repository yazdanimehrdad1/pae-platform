import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { devicesApi } from "@/api/devices";
import { getErrorMessage } from "@/api/client";
import type { DevicePoint, DevicePointCreateRequest, DevicePointUpdateRequest } from "@/api/types/devicePoints";
import { toast } from "@/shared/hooks/useToast";
import { deviceRecordKey } from "./useDeviceRecord";

export type PointChanges = {
  updates: { id: number; payload: DevicePointUpdateRequest }[];
  creates: DevicePointCreateRequest[];
};

/** The device's points (deleted ones included), grouped as the page shows them, and the edits to
 * them. Every edit reloads the points and the device record. `onDeleted` runs after a delete. */
export function useDevicePoints(siteId: string | undefined, deviceId: number, { onDeleted }: { onDeleted: () => void }) {
  const queryClient = useQueryClient();
  const pointsQueryKey = ["device-points", siteId, deviceId];
  const { data: allPoints = [] } = useQuery({
    queryKey: pointsQueryKey,
    queryFn: () => devicesApi.getPoints(siteId!, deviceId, { include_deleted: true }),
    enabled: !!siteId && Number.isFinite(deviceId),
  });

  const activePoints = allPoints.filter(point => !point.deleted_at);
  const nativePoints = activePoints.filter(point => point.category === "NATIVE");
  const groups = {
    activePoints,
    // Virtual points have no register, so they get their own list and editor instead of the grid.
    registerPoints: activePoints.filter(point => point.category !== "VIRTUAL"),
    virtualPoints: activePoints.filter(point => point.category === "VIRTUAL"),
    // A standardized point shows the readings of a NATIVE point on this device once linked to it.
    standardizedPoints: activePoints.filter(point => point.category === "STANDARDIZED"),
    nativePoints,
    recordedNativePoints: nativePoints.filter(point => point.record_enabled !== false),
    deletedPoints: allPoints.filter(point => point.deleted_at),
  };

  const invalidatePoints = () => {
    queryClient.invalidateQueries({ queryKey: pointsQueryKey });
    queryClient.invalidateQueries({ queryKey: deviceRecordKey(siteId, deviceId) });
  };

  const savePoints = useMutation({
    mutationFn: async (changes: PointChanges) => {
      for (const update of changes.updates) {
        await devicesApi.updatePoint(siteId!, deviceId, update.id, update.payload);
      }
      if (changes.creates.length > 0) {
        await devicesApi.bulkUpsertPoints(siteId!, deviceId, changes.creates);
      }
    },
    onSuccess: () => {
      invalidatePoints();
      toast({ title: "Points saved" });
    },
    onError: (error) => toast({ title: "Failed to save points", description: getErrorMessage(error), variant: "destructive" }),
  });

  const deletePoint = useMutation({
    mutationFn: ({ id, mode }: { id: number; mode: "soft" | "hard" }) =>
      devicesApi.deletePoints(siteId!, deviceId, [id], { mode, confirm: mode === "hard" }),
    onSuccess: (_, variables) => {
      invalidatePoints();
      toast({ title: variables.mode === "hard" ? "Point permanently deleted" : "Point deleted" });
      onDeleted();
    },
    onError: (error) => toast({ title: "Failed to delete point", description: getErrorMessage(error), variant: "destructive" }),
  });

  const restorePoint = useMutation({
    mutationFn: (id: number) => devicesApi.restorePoint(siteId!, deviceId, id),
    onSuccess: () => {
      invalidatePoints();
      toast({ title: "Point restored" });
    },
    onError: (error) => toast({ title: "Failed to restore point", description: getErrorMessage(error), variant: "destructive" }),
  });

  const unlinkPoint = useMutation({
    mutationFn: (point: DevicePoint) => devicesApi.unlinkPoint(siteId!, deviceId, point.id),
    onSuccess: (point) => {
      invalidatePoints();
      toast({ title: `${point.name} unlinked` });
    },
    onError: (error) => toast({ title: "Failed to unlink point", description: getErrorMessage(error), variant: "destructive" }),
  });

  return { ...groups, invalidatePoints, savePoints, deletePoint, restorePoint, unlinkPoint };
}
