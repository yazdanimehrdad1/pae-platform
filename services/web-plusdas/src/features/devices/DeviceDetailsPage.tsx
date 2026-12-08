import { useState } from "react";
import { useLocation, useNavigate, Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Breadcrumb, BreadcrumbItem, BreadcrumbLink, BreadcrumbList, BreadcrumbPage, BreadcrumbSeparator } from "@/components/ui/breadcrumb";
import { ArrowLeft, Pencil } from "lucide-react";
import type { Device } from "@/api/types/devices";
import type { DevicePoint } from "@/api/types/devicePoints";
import { DeviceFormDialog } from "@/features/sites/components/DeviceFormDialog";
import { HideOnPhone } from "@/shared/components/HideOnPhone";
import { useBreakpoint } from "@/shared/hooks/useBreakpoint";
import { DeletePointDialog } from "./components/DeletePointDialog";
import { DeviceLiveStatusCard } from "./components/DeviceLiveStatusCard";
import { DeviceMetadataCard } from "./components/DeviceMetadataCard";
import { DevicePointsCard } from "./components/DevicePointsCard";
import { PointLinkDialog } from "./components/standardized/PointLinkDialog";
import { VirtualPointDialog } from "./components/virtual/VirtualPointDialog";
import { useDevicePing } from "./hooks/useDevicePing";
import { useDevicePoints } from "./hooks/useDevicePoints";
import { useDeviceRecord } from "./hooks/useDeviceRecord";
import { useScanRangesEditor } from "./hooks/useScanRangesEditor";
import { deviceSummary } from "./lib/deviceSummary";

// One device: its metadata (scan ranges for Modbus), a ping, and its points. The device and its
// site come in the navigation state from the Devices page; backend-ot's record replaces them once loaded.
export default function DeviceDetails() {
  const location = useLocation();
  const isPhone = useBreakpoint() === "phone";
  const navigate = useNavigate();

  const device: Device | undefined = location.state?.device;
  const selectedSite = location.state?.selectedSite;
  const siteId: string | undefined = selectedSite?.id;

  const [editDeviceOpen, setEditDeviceOpen] = useState(false);
  const { deviceId, liveDevice, pvArray, saveDevice } = useDeviceRecord(siteId, device, { loadPvArray: editDeviceOpen });
  const [deletingPoint, setDeletingPoint] = useState<DevicePoint | null>(null);
  const points = useDevicePoints(siteId, deviceId, { onDeleted: () => setDeletingPoint(null) });
  const scanRanges = useScanRangesEditor(siteId, deviceId, liveDevice);
  const { pingResult, isPinging, pingError, ping } = useDevicePing(siteId, device?.id);
  const [virtualDialog, setVirtualDialog] = useState<{ open: boolean; point: DevicePoint | null }>({ open: false, point: null });
  const [linkDialog, setLinkDialog] = useState<{ open: boolean; point: DevicePoint | null }>({ open: false, point: null });

  if (!device) {
    return (
      <div className="p-4 md:p-6 text-center">
        <h2 className="text-xl font-bold">Device Not Found</h2>
        <Button className="mt-4" onClick={() => navigate('/site-devices')}>
          Back to Devices
        </Button>
      </div>
    );
  }

  const summary = deviceSummary(device, liveDevice);
  const hasDeviceIds = Boolean(siteId) && Number.isFinite(deviceId);

  return (
    <div className="h-full flex flex-col">
      <div className="border-b border-border p-4 md:p-6">
        <Breadcrumb className="mb-4">
          <BreadcrumbList>
            <BreadcrumbItem>
              <BreadcrumbLink asChild>
                <Link to="/sites">Sites</Link>
              </BreadcrumbLink>
            </BreadcrumbItem>
            <BreadcrumbSeparator />
            <BreadcrumbItem>
              <BreadcrumbLink asChild>
                <Link to="/site-devices" state={{ selectedSite: location.state?.selectedSite }}>
                  Devices
                </Link>
              </BreadcrumbLink>
            </BreadcrumbItem>
            <BreadcrumbSeparator />
            <BreadcrumbItem>
              <BreadcrumbPage>{summary.name}</BreadcrumbPage>
            </BreadcrumbItem>
          </BreadcrumbList>
        </Breadcrumb>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl md:text-3xl font-bold text-foreground flex items-center gap-3">
              {summary.name}
              <Badge variant={device.status === 'online' ? 'default' : 'secondary'} className={
                device.status === 'online' ? 'bg-success text-success-foreground' :
                  device.status === 'warning' ? 'bg-warning text-warning-foreground' : 'bg-destructive text-destructive-foreground'
              }>
                {device.status}
              </Badge>
            </h1>
            <p className="text-muted-foreground mt-1">
              {summary.make} {summary.model}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <HideOnPhone>
            <Button variant="outline" size="sm" disabled={!liveDevice} onClick={() => setEditDeviceOpen(true)}>
              <Pencil className="w-4 h-4 mr-2" />Edit Device
            </Button>
            </HideOnPhone>
            <Button variant="outline" size="sm" onClick={() => navigate(-1)}>
              <ArrowLeft className="w-4 h-4 mr-2" />
              Back
            </Button>
          </div>
        </div>
      </div>

      <div className="flex-1 overflow-auto p-4 md:p-6">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <DeviceMetadataCard summary={summary} liveDevice={liveDevice} scanRanges={scanRanges} canEditScanRanges={!isPhone} />
          <DeviceLiveStatusCard pingResult={pingResult} pingError={pingError} isPinging={isPinging} onPing={ping} />
        </div>

        <DevicePointsCard
          siteId={siteId}
          deviceId={deviceId}
          deviceName={summary.name}
          points={points}
          canEdit={!!liveDevice}
          readOnly={isPhone}
          onAddVirtual={() => setVirtualDialog({ open: true, point: null })}
          onEditVirtual={(point) => setVirtualDialog({ open: true, point })}
          onLink={(point) => setLinkDialog({ open: true, point })}
          onRequestDelete={setDeletingPoint}
        />
      </div>

      {hasDeviceIds && siteId && (
        <VirtualPointDialog
          open={virtualDialog.open}
          onOpenChange={(open) => setVirtualDialog(previous => ({ ...previous, open }))}
          siteId={siteId}
          deviceId={deviceId}
          point={virtualDialog.point}
        />
      )}

      {hasDeviceIds && siteId && (
        <PointLinkDialog
          open={linkDialog.open}
          onOpenChange={(open) => setLinkDialog(previous => ({ ...previous, open }))}
          siteId={siteId}
          deviceId={deviceId}
          point={linkDialog.point}
          sources={points.nativePoints}
        />
      )}

      <DeviceFormDialog
        open={editDeviceOpen}
        onOpenChange={setEditDeviceOpen}
        device={liveDevice}
        pvArray={pvArray}
        onSubmit={saveDevice}
      />

      <DeletePointDialog
        point={deletingPoint}
        isDeleting={points.deletePoint.isPending}
        onDelete={(point, mode) => points.deletePoint.mutate({ id: point.id, mode })}
        onClose={() => setDeletingPoint(null)}
      />
    </div>
  );
}
