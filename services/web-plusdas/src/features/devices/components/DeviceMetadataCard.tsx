import { Info } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { DeviceRecord } from "@/api/types/devices";
import type { ScanRangesEditor } from "../hooks/useScanRangesEditor";
import type { DeviceSummary } from "../lib/deviceSummary";
import { ScanRangesSection } from "./ScanRangesSection";

export function DeviceMetadataCard({ summary, liveDevice, scanRanges, canEditScanRanges }: {
  summary: DeviceSummary;
  liveDevice: DeviceRecord | undefined;
  scanRanges: ScanRangesEditor;
  canEditScanRanges: boolean;
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Info className="w-5 h-5" />
          Device Metadata
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        {Object.entries(summary.sections).map(([section, data]) => (
          <div key={section} className={`bg-muted/50 rounded-lg p-4 border-2 ${section === 'Connectivity' ? 'border-border' : 'border-success'}`}>
            <h4 className="font-medium mb-3 capitalize text-sm text-foreground/80 border-b border-border/50 pb-1">{section}</h4>
            <div className="grid grid-cols-2 gap-4">
              {Object.entries(data).map(([key, value]) => (
                <div key={key}>
                  <span className="text-xs text-muted-foreground block">{key}</span>
                  <span className="text-sm font-medium">{value}</span>
                </div>
              ))}
            </div>
            {section === 'Connectivity' && summary.isModbus && (
              <ScanRangesSection liveDevice={liveDevice} editor={scanRanges} canEdit={canEditScanRanges} />
            )}
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
