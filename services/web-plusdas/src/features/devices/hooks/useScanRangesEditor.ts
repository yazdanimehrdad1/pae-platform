import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { devicesApi } from "@/api/devices";
import { getErrorMessage } from "@/api/client";
import type { DeviceRecord, DeviceScanRanges } from "@/api/types/devices";
import { toast } from "@/shared/hooks/useToast";
import {
  isScanRangesDraftValid, toEditableScanRanges, toScanRanges, type EditableRange, type EditableScanRanges, type ScanRangeKind,
} from "../lib/scanRanges";
import { deviceRecordKey } from "./useDeviceRecord";

/** Editing a Modbus device's scan ranges: a draft of text rows, saved (and locked) or reset to
 * backend-ot's auto-computed ranges. */
export function useScanRangesEditor(siteId: string | undefined, deviceId: number, liveDevice: DeviceRecord | undefined) {
  const queryClient = useQueryClient();
  const [isEditing, setIsEditing] = useState(false);
  const [draft, setDraft] = useState<EditableScanRanges | null>(null);

  const saveRanges = useMutation({
    mutationFn: (ranges: DeviceScanRanges) => devicesApi.setScanRanges(siteId!, deviceId, ranges),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: deviceRecordKey(siteId, deviceId) });
      toast({ title: "Scan ranges saved and locked" });
      setIsEditing(false);
      setDraft(null);
    },
    onError: (error) => toast({ title: "Failed to save scan ranges", description: getErrorMessage(error), variant: "destructive" }),
  });

  const resetRanges = useMutation({
    mutationFn: () => devicesApi.resetScanRanges(siteId!, deviceId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: deviceRecordKey(siteId, deviceId) });
      toast({ title: "Scan ranges reset to auto-computed" });
    },
    onError: (error) => toast({ title: "Failed to reset scan ranges", description: getErrorMessage(error), variant: "destructive" }),
  });

  const isDraftValid = isScanRangesDraftValid(draft);

  return {
    isEditing,
    draft,
    isDraftValid,
    isSaving: saveRanges.isPending,
    isResetting: resetRanges.isPending,
    startEditing: () => {
      setDraft(toEditableScanRanges(liveDevice?.scan_ranges));
      setIsEditing(true);
    },
    cancelEditing: () => {
      setDraft(null);
      setIsEditing(false);
    },
    addRow: (kind: ScanRangeKind) => {
      setDraft(previous => previous && { ...previous, [kind]: [...previous[kind], { start_index: "", count: "" }] });
    },
    removeRow: (kind: ScanRangeKind, index: number) => {
      setDraft(previous => previous && { ...previous, [kind]: previous[kind].filter((_, rowIndex) => rowIndex !== index) });
    },
    updateRow: (kind: ScanRangeKind, index: number, field: keyof EditableRange, value: string) => {
      setDraft(previous => previous && {
        ...previous,
        [kind]: previous[kind].map((row, rowIndex) => rowIndex === index ? { ...row, [field]: value } : row),
      });
    },
    save: () => {
      if (!draft || !isDraftValid) return;
      saveRanges.mutate(toScanRanges(draft));
    },
    reset: () => resetRanges.mutate(),
  };
}

export type ScanRangesEditor = ReturnType<typeof useScanRangesEditor>;
