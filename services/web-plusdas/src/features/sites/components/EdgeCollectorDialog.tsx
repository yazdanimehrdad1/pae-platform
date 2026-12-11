import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Copy } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { getErrorMessage } from "@/api/client";
import { edgeCollectorsApi } from "@/api/edgeCollectors";
import type { EdgeCollector, EdgeCollectorSettings, EdgeCollectorToken } from "@/api/types/edgeCollectors";
import type { SiteRecord } from "@/api/types/sites";
import { toast } from "@/shared/hooks/useToast";
import { EDGE_COLLECTOR_REFRESH_MS } from "@/shared/config/polling";
import { formatDateTimeOrNever } from "@/shared/lib/format";
import { EDGE_CONNECTION_LABELS, edgeConnection, isPlanCurrent } from "../lib/edgeCollectors";
import { EdgeDevicesOnBox } from "./EdgeDevicesOnBox";

const EDGE_COLLECTOR_KEY = "edge-collector";
const DEFAULT_PORT = "502";

/** The edge collector (a box on site) of an edge-mode site: pair one, see how it is doing, change
 * where it finds the site aggregator, replace its token or unpair it. Set up apart from the site form. */
export function EdgeCollectorDialog({ site, onOpenChange }: {
  site: SiteRecord;
  onOpenChange: (open: boolean) => void;
}) {
  const queryClient = useQueryClient();
  const collector = useQuery({
    queryKey: [EDGE_COLLECTOR_KEY, site.site_id],
    queryFn: () => edgeCollectorsApi.get(site.site_id),
    refetchInterval: EDGE_COLLECTOR_REFRESH_MS,
  });
  const [name, setName] = useState("");
  const [host, setHost] = useState("");
  const [port, setPort] = useState(DEFAULT_PORT);
  const [shownToken, setShownToken] = useState<string | null>(null);

  // Fill the form from the saved settings, not on every status refresh (that would undo typing).
  const savedName = collector.data?.name ?? "";
  const savedHost = collector.data?.aggregator_host ?? "";
  const savedPort = collector.data ? String(collector.data.aggregator_port) : DEFAULT_PORT;
  useEffect(() => {
    setName(savedName);
    setHost(savedHost);
    setPort(savedPort);
  }, [savedName, savedHost, savedPort]);

  const portNumber = Number(port);
  const portValid = Number.isInteger(portNumber) && portNumber >= 1 && portNumber <= 65535;
  const canSave = name.trim() !== "" && portValid;
  const settings = (): EdgeCollectorSettings => ({
    name: name.trim(),
    aggregator_host: host.trim() === "" ? null : host.trim(),
    aggregator_port: portNumber,
  });

  const refresh = () => queryClient.invalidateQueries({ queryKey: [EDGE_COLLECTOR_KEY, site.site_id] });
  const showToken = (result: EdgeCollectorToken) => {
    setShownToken(result.token);
    refresh();
  };
  const failed = (title: string) => (error: Error) =>
    toast({ title, description: getErrorMessage(error), variant: "destructive" });

  const pair = useMutation({
    mutationFn: () => edgeCollectorsApi.pair(site.site_id, settings()),
    onSuccess: showToken,
    onError: failed("Failed to pair the box"),
  });
  const save = useMutation({
    mutationFn: () => edgeCollectorsApi.update(site.site_id, settings()),
    onSuccess: () => { refresh(); toast({ title: "Edge collector saved" }); },
    onError: failed("Failed to save the edge collector"),
  });
  const replaceToken = useMutation({
    mutationFn: () => edgeCollectorsApi.replaceToken(site.site_id),
    onSuccess: showToken,
    onError: failed("Failed to replace the token"),
  });
  const unpair = useMutation({
    mutationFn: () => edgeCollectorsApi.unpair(site.site_id),
    onSuccess: () => { refresh(); toast({ title: "Box unpaired" }); onOpenChange(false); },
    onError: failed("Failed to unpair the box"),
  });

  const paired = collector.data ?? null;

  return (
    <Dialog open onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Edge collector: {site.name}</DialogTitle>
          <DialogDescription>
            The box on site that reads this site's devices and sends their readings to PlusDAS.
            {collector.data === null && !shownToken && " No box paired yet."}
          </DialogDescription>
        </DialogHeader>

        {collector.isError ? (
          <p className="text-sm text-destructive">{getErrorMessage(collector.error)}</p>
        ) : (
          <div className="space-y-4">
            {shownToken && <TokenOnce token={shownToken} />}
            {paired && <CollectorStatus collector={paired} />}
            {paired && <EdgeDevicesOnBox collector={paired} />}

            <div className="space-y-1">
              <Label htmlFor="edge_name">Box name</Label>
              <Input id="edge_name" placeholder="e.g. its serial number" value={name} onChange={event => setName(event.target.value)} />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div className="space-y-1 sm:col-span-2">
                <Label htmlFor="edge_aggregator_host">Site aggregator (on the site network)</Label>
                <Input id="edge_aggregator_host" placeholder="e.g. 192.168.1.10" value={host} onChange={event => setHost(event.target.value)} />
              </div>
              <div className="space-y-1">
                <Label htmlFor="edge_aggregator_port">Port</Label>
                <Input id="edge_aggregator_port" type="number" value={port} onChange={event => setPort(event.target.value)} />
                {!portValid && <p className="text-xs text-destructive">1 to 65535</p>}
              </div>
            </div>
            <p className="text-xs text-muted-foreground">
              Devices set to read from the aggregator are read here. Leave it empty to read every device at its own address.
            </p>
          </div>
        )}

        <DialogFooter className="gap-2 flex-wrap">
          {paired ? (
            <>
              <Button type="button" variant="outline" disabled={unpair.isPending} onClick={() => unpair.mutate()}>
                Unpair
              </Button>
              <Button type="button" variant="outline" disabled={replaceToken.isPending} onClick={() => replaceToken.mutate()}>
                Replace token
              </Button>
              <Button type="button" disabled={!canSave || save.isPending} onClick={() => save.mutate()}>
                {save.isPending ? "Saving..." : "Save"}
              </Button>
            </>
          ) : (
            <Button type="button" disabled={!canSave || pair.isPending || collector.isLoading} onClick={() => pair.mutate()}>
              {pair.isPending ? "Pairing..." : "Pair box"}
            </Button>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

function TokenOnce({ token }: { token: string }) {
  const copy = () => {
    void navigator.clipboard.writeText(token).then(() => toast({ title: "Token copied" }));
  };
  return (
    <div className="rounded-md border border-amber-500/50 bg-amber-500/10 p-3 space-y-2">
      <p className="text-sm font-medium">Put this token on the box now. It is shown only once.</p>
      <div className="flex items-center gap-2">
        <code className="flex-1 min-w-0 break-all rounded bg-background px-2 py-1 text-xs" data-testid="edge-token">{token}</code>
        <Button type="button" variant="ghost" size="icon" className="h-8 w-8 shrink-0" aria-label="Copy token" onClick={copy}>
          <Copy className="w-4 h-4" />
        </Button>
      </div>
    </div>
  );
}

function CollectorStatus({ collector }: { collector: EdgeCollector }) {
  const connection = edgeConnection(collector, new Date());
  const rows: [string, string][] = [
    ["Status", EDGE_CONNECTION_LABELS[connection]],
    ["Last contact", formatDateTimeOrNever(collector.last_seen_at ?? null)],
    ["Newest reading", formatDateTimeOrNever(collector.last_reading_at ?? null)],
    ["Waiting on the box", collector.queue_depth == null ? "Unknown" : `${collector.queue_depth} batch(es)`],
    ["Point list", collector.last_seen_at ? (isPlanCurrent(collector) ? "Current" : "Update pending") : "Not fetched yet"],
    ["Software", collector.software_version ?? "Unknown"],
    ["Token", `${collector.token_prefix}…`],
  ];
  return (
    <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm rounded-md border p-3">
      {rows.map(([label, value]) => (
        <div key={label} className="contents">
          <dt className="text-muted-foreground">{label}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}
