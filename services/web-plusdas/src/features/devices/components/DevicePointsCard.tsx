import { Database, Plus, RotateCcw, Trash2 } from "lucide-react";
import type { DevicePoint } from "@/api/types/devicePoints";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { EDIT_ON_LARGER_SCREEN, HideOnPhone } from "@/shared/components/HideOnPhone";
import type { useDevicePoints } from "../hooks/useDevicePoints";
import { PointsCsvActions } from "./csv/PointsCsvActions";
import { DevicePointsGrid } from "./DevicePointsGrid";
import { StandardizedPointsList } from "./standardized/StandardizedPointsList";
import { VirtualPointsList } from "./virtual/VirtualPointsList";

type DevicePoints = ReturnType<typeof useDevicePoints>;

// The device's points: the register grid, standardized and virtual lists (Active tab), and the
// soft-deleted points with Restore (Deleted tab). Dialogs are opened through the callbacks.
export function DevicePointsCard({ siteId, deviceId, deviceName, points, canEdit, readOnly, onAddVirtual, onEditVirtual, onLink, onRequestDelete }: {
  siteId: string | undefined;
  deviceId: number;
  deviceName: string;
  points: DevicePoints;
  /** False until backend-ot's device record has loaded. */
  canEdit: boolean;
  /** Phones: view only. */
  readOnly: boolean;
  onAddVirtual: () => void;
  onEditVirtual: (point: DevicePoint) => void;
  onLink: (point: DevicePoint) => void;
  onRequestDelete: (point: DevicePoint) => void;
}) {
  const { activePoints, registerPoints, standardizedPoints, nativePoints, recordedNativePoints, virtualPoints, deletedPoints } = points;
  return (
    <Card className="mt-6">
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-3 space-y-0">
        <CardTitle className="flex flex-wrap items-center gap-2">
          <Database className="w-5 h-5" />
          Device Points
          <span className="text-sm font-normal text-muted-foreground">
            {recordedNativePoints.length} of {nativePoints.length} native points recorded
          </span>
        </CardTitle>
        <HideOnPhone note={EDIT_ON_LARGER_SCREEN}>
          <div className="flex flex-wrap items-center gap-2">
            {siteId && (
              <PointsCsvActions siteId={siteId} deviceId={deviceId} deviceName={deviceName}
                disabled={!canEdit} onImported={points.invalidatePoints} />
            )}
            <Button variant="outline" size="sm" className="gap-1" disabled={!canEdit} onClick={onAddVirtual}>
              <Plus className="w-4 h-4" />Add virtual point
            </Button>
          </div>
        </HideOnPhone>
      </CardHeader>
      <CardContent>
        <Tabs defaultValue="active">
          <TabsList>
            <TabsTrigger value="active">Active ({activePoints.length})</TabsTrigger>
            <TabsTrigger value="deleted">Deleted ({deletedPoints.length})</TabsTrigger>
          </TabsList>

          <TabsContent value="active">
            <DevicePointsGrid
              points={registerPoints}
              disabled={!canEdit}
              readOnly={readOnly}
              isSaving={points.savePoints.isPending}
              onSave={(changes) => points.savePoints.mutateAsync(changes)}
              onRequestDelete={onRequestDelete}
            />
            <div className="mt-6 space-y-2">
              <h3 className="text-sm font-semibold">Standardized points ({standardizedPoints.length})</h3>
              <StandardizedPointsList
                points={standardizedPoints}
                sources={nativePoints}
                disabled={!canEdit || points.unlinkPoint.isPending}
                onLink={onLink}
                onUnlink={(point) => points.unlinkPoint.mutate(point)}
              />
            </div>
            <div className="mt-6 space-y-2">
              <h3 className="text-sm font-semibold">Virtual points ({virtualPoints.length})</h3>
              <VirtualPointsList
                siteId={siteId}
                points={virtualPoints}
                onEdit={onEditVirtual}
                onDelete={onRequestDelete}
              />
            </div>
          </TabsContent>

          <TabsContent value="deleted">
            {deletedPoints.length === 0 ? (
              <p className="text-muted-foreground py-12 text-center">No deleted points</p>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Name</TableHead>
                    <TableHead>Category</TableHead>
                    <TableHead>Deleted</TableHead>
                    <TableHead></TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {deletedPoints.map((point) => (
                    <TableRow key={point.id}>
                      <TableCell className="font-medium">{point.name}</TableCell>
                      <TableCell><Badge variant="outline">{point.category}</Badge></TableCell>
                      <TableCell>{point.deleted_at ? new Date(point.deleted_at).toLocaleString() : '—'}</TableCell>
                      <TableCell className="text-right">
                        <div className="flex justify-end gap-1">
                          <Button
                            variant="outline" size="sm" className="gap-1"
                            disabled={points.restorePoint.isPending}
                            onClick={() => points.restorePoint.mutate(point.id)}
                          >
                            <RotateCcw className="w-3 h-3" />Restore
                          </Button>
                          <Button variant="ghost" size="icon" className="h-8 w-8" onClick={() => onRequestDelete(point)}>
                            <Trash2 className="w-4 h-4" />
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>
  );
}
