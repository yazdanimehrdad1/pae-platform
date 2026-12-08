import { Activity, Radio } from "lucide-react";
import type { PingProbe, PingResult } from "@/api/types/devices";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function DeviceLiveStatusCard({ pingResult, pingError, isPinging, onPing }: {
  pingResult: PingResult | null;
  pingError: string | null;
  isPinging: boolean;
  onPing: () => void;
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Activity className="w-5 h-5" />
          Live Status
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="min-h-[200px] flex flex-col items-center justify-center text-muted-foreground bg-muted/10 rounded-md border-dashed border-2">
          <Activity className="w-12 h-12 mb-4 opacity-50" />
          <p>Device Control Component Placeholder</p>
        </div>

        <div className="border-t pt-4">
          <div className="flex items-center justify-between mb-3">
            <span className="text-sm font-medium">Device Ping</span>
            <Button size="sm" onClick={onPing} disabled={isPinging}>
              <Radio className="w-4 h-4 mr-2" />
              {isPinging ? 'Pinging...' : 'Ping'}
            </Button>
          </div>

          {pingError && (
            <div className="text-sm text-destructive bg-destructive/10 rounded-md p-3">
              {pingError}
            </div>
          )}

          {pingResult && (
            <div className="space-y-3">
              <PingProbeResult title="Aggregator" probe={pingResult.aggregator} usedForReads={pingResult.read_from_aggregator} />
              <PingProbeResult title="Device IP" probe={pingResult.device} usedForReads={!pingResult.read_from_aggregator} />
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}

function PingProbeResult({ title, probe, usedForReads }: { title: string; probe: PingProbe; usedForReads: boolean }) {
  return (
    <div className="bg-muted/50 rounded-lg p-4 border-2 border-border space-y-2 text-sm">
      <div className="flex items-center justify-between border-b border-border/50 pb-1">
        <span className="font-medium text-foreground/80">{title}</span>
        {usedForReads && <Badge variant="outline">Used for reads</Badge>}
      </div>
      <div className="flex justify-between">
        <span className="text-muted-foreground">Reachable</span>
        <Badge className={probe.reachable ? 'bg-success text-success-foreground' : 'bg-destructive text-destructive-foreground'}>
          {probe.reachable ? 'Yes' : 'No'}
        </Badge>
      </div>
      <div className="flex justify-between">
        <span className="text-muted-foreground">Latency</span>
        <span className="font-medium tabular-nums">{probe.latency_ms != null ? `${probe.latency_ms.toFixed(2)} ms` : '—'}</span>
      </div>
      <div className="flex justify-between gap-2">
        <span className="text-muted-foreground">Host</span>
        <span className="font-medium break-all text-right">{probe.host}:{probe.port}</span>
      </div>
      {probe.error && (
        <div className="flex justify-between gap-2">
          <span className="text-muted-foreground">Error</span>
          <span className="font-medium text-destructive text-right">{probe.error}</span>
        </div>
      )}
    </div>
  );
}
