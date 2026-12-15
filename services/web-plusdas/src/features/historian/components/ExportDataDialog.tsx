import { useState } from "react";
import { historianApi } from "@/api/historian";
import { getErrorMessage } from "@/api/client";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import { downloadBlob } from "@/shared/lib/download";
import type { TimeWindow, Trend } from "../types";
import { exportRequest, trendExportPoints } from "../lib/exportTrends";

/** Export Data: pick trends (those on screen start picked), then download every stored reading of
 * their points over the page's window: one CSV, or a zip of one CSV per trend. */
export function ExportDataDialog({ open, onOpenChange, siteId, trends, visibleTrendIds, timeWindow, timeZone }: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  siteId: string;
  trends: Trend[];
  visibleTrendIds: string[];
  timeWindow: TimeWindow;
  timeZone: string;
}) {
  const [chosenIds, setChosenIds] = useState<string[]>([]);
  const [isExporting, setIsExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // Each opening starts from the trends on screen.
  const [wasOpen, setWasOpen] = useState(false);
  if (open !== wasOpen) {
    setWasOpen(open);
    if (open) {
      setChosenIds(visibleTrendIds.filter(trendId => trends.some(trend => trend.id === trendId && trendExportPoints(trend.points).pointIds.length > 0)));
      setError(null);
    }
  }

  const toggle = (trendId: string, checked: boolean) =>
    setChosenIds(previous => (checked ? [...previous, trendId] : previous.filter(id => id !== trendId)));
  const chosenTrends = trends.filter(trend => chosenIds.includes(trend.id));
  const request = exportRequest(chosenTrends, timeWindow, timeZone);

  const runExport = async () => {
    if (!request) return;
    setIsExporting(true);
    setError(null);
    try {
      const file = await historianApi.exportTrends(siteId, request);
      downloadBlob(file.fileName ?? (request.trends.length > 1 ? "historian.zip" : "historian.csv"), file.blob);
      onOpenChange(false);
    } catch (exportError) {
      setError(getErrorMessage(exportError, "The export failed"));
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Export Data</DialogTitle>
          <DialogDescription>
            Every stored reading of the chosen trends over the current time window. One trend downloads a CSV file;
            several download a zip file with one CSV per trend.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3 py-2">
          {trends.length === 0 && <p className="text-sm text-muted-foreground">There are no trends yet.</p>}
          {trends.map(trend => {
            const { pointIds, skippedFunctions } = trendExportPoints(trend.points);
            const checkboxId = `export-trend-${trend.id}`;
            return (
              <div key={trend.id} className="flex items-start gap-3">
                <Checkbox
                  id={checkboxId}
                  checked={chosenIds.includes(trend.id)}
                  disabled={pointIds.length === 0}
                  onCheckedChange={checked => toggle(trend.id, checked === true)}
                />
                <div className="grid gap-0.5">
                  <Label htmlFor={checkboxId}>{trend.name}</Label>
                  <span className="text-xs text-muted-foreground">
                    {pointIds.length === 0 ? "No points to export" : `${pointIds.length} point${pointIds.length === 1 ? "" : "s"}`}
                    {skippedFunctions > 0 && ` (${skippedFunctions} site function${skippedFunctions === 1 ? "" : "s"} not exported)`}
                  </span>
                </div>
              </div>
            );
          })}
          {error && <p className="text-sm text-destructive">{error}</p>}
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button onClick={runExport} disabled={!request || isExporting}>{isExporting ? "Exporting…" : "Export"}</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
