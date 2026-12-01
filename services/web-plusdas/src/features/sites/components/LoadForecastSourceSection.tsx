import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { getErrorMessage } from "@/api/client";
import { devicesApi } from "@/api/devices";
import { loadForecastApi } from "@/api/loadForecast";
import { toast } from "@/shared/hooks/use-toast";

const SOURCE_KEY = "load-forecast-source";

/** The admin's choice of the point the site's load forecast (intelli-gateway) is built from:
 * one native or virtual power point (W, kW or MW; consumption positive). Saved on its own,
 * apart from the site form. */
export function LoadForecastSourceSection({ siteId }: { siteId: string }) {
  const queryClient = useQueryClient();
  const source = useQuery({
    queryKey: [SOURCE_KEY, siteId],
    queryFn: () => loadForecastApi.getSource(siteId).catch(() => null),
  });
  const devices = useQuery({
    queryKey: ["site-devices-with-points", siteId],
    queryFn: () => devicesApi.getBySiteWithPoints(siteId),
  });
  const [deviceId, setDeviceId] = useState("");
  const [pointId, setPointId] = useState("");

  useEffect(() => {
    setDeviceId(source.data ? String(source.data.device_id) : "");
    setPointId(source.data ? String(source.data.point_id) : "");
  }, [source.data]);

  const device = devices.data?.find(entry => String(entry.deviceId) === deviceId);
  // Native and virtual points only: standardized ones are placeholders that hold no readings.
  const points = device ? [...device.groups.native, ...device.groups.virtual] : [];

  const onDone = (title: string) => {
    // Same key as the Historian's asset tree, so its "Load forecast" folder follows.
    queryClient.invalidateQueries({ queryKey: [SOURCE_KEY, siteId] });
    toast({ title });
  };
  const save = useMutation({
    mutationFn: () => loadForecastApi.setSource(siteId, { device_id: Number(deviceId), point_id: Number(pointId) }),
    onSuccess: () => onDone("Load forecast source saved"),
    onError: error => toast({ title: "Failed to save the load forecast source", description: getErrorMessage(error), variant: "destructive" }),
  });
  const clear = useMutation({
    mutationFn: () => loadForecastApi.deleteSource(siteId),
    onSuccess: () => onDone("Load forecast turned off"),
    onError: error => toast({ title: "Failed to clear the load forecast source", description: getErrorMessage(error), variant: "destructive" }),
  });
  const unchanged = source.data != null
    && String(source.data.device_id) === deviceId && String(source.data.point_id) === pointId;

  return (
    <fieldset className="space-y-2 rounded-md border border-border p-3" data-testid="load-forecast-source">
      <legend className="px-1 text-sm font-medium">Load forecast</legend>
      <p className="text-xs text-muted-foreground">
        The point whose history the site load forecast averages: a meter's power (W, kW or MW,
        consumption positive) or a virtual point that sums or flips meters.
      </p>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <div className="space-y-1">
          <Label htmlFor="load-source-device">Device</Label>
          <Select value={deviceId} onValueChange={value => { setDeviceId(value); setPointId(""); }}>
            <SelectTrigger id="load-source-device"><SelectValue placeholder="Choose a device" /></SelectTrigger>
            <SelectContent>
              {(devices.data ?? []).map(entry => (
                <SelectItem key={entry.deviceId} value={String(entry.deviceId)}>{entry.deviceName}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div className="space-y-1">
          <Label htmlFor="load-source-point">Point</Label>
          <Select value={pointId} onValueChange={setPointId} disabled={!device}>
            <SelectTrigger id="load-source-point"><SelectValue placeholder="Choose a point" /></SelectTrigger>
            <SelectContent>
              {points.map(point => (
                <SelectItem key={point.id} value={String(point.id)}>
                  {point.name}{point.unit ? ` (${point.unit})` : ""}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>
      <div className="flex flex-wrap justify-end gap-2">
        <Button
          type="button"
          variant="outline"
          size="sm"
          disabled={!source.data || clear.isPending}
          onClick={() => clear.mutate()}
        >
          Clear
        </Button>
        <Button
          type="button"
          size="sm"
          disabled={!deviceId || !pointId || unchanged || save.isPending}
          onClick={() => save.mutate()}
        >
          {save.isPending ? "Saving..." : "Save source"}
        </Button>
      </div>
    </fieldset>
  );
}
