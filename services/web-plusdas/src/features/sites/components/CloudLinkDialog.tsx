import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { getErrorMessage } from "@/api/client";
import { cloudLinksApi } from "@/api/cloudLinks";
import type { CloudLinkType } from "@/api/types/cloudLinks";
import type { SiteRecord } from "@/api/types/sites";
import { toast } from "@/shared/hooks/useToast";
import { CLOUD_LINK_TYPE_HINTS, CLOUD_LINK_TYPE_LABELS } from "../lib/cloudLinks";

const CLOUD_LINK_KEY = "cloud-link";
const DEFAULT_PORT = "502";

/** Where the cloud poller reaches a cloud-mode site's aggregator. Set up on its own, apart from the
 * site form; without a link the site uses the default aggregator. */
export function CloudLinkDialog({ site, onOpenChange }: {
  site: SiteRecord;
  onOpenChange: (open: boolean) => void;
}) {
  const queryClient = useQueryClient();
  const link = useQuery({
    queryKey: [CLOUD_LINK_KEY, site.site_id],
    queryFn: () => cloudLinksApi.get(site.site_id),
  });
  const [host, setHost] = useState("");
  const [port, setPort] = useState(DEFAULT_PORT);
  const [linkType, setLinkType] = useState<CloudLinkType>("vpn");
  const [riskAccepted, setRiskAccepted] = useState(false);

  useEffect(() => {
    setHost(link.data?.aggregator_host ?? "");
    setPort(link.data ? String(link.data.aggregator_port) : DEFAULT_PORT);
    setLinkType(link.data?.link_type ?? "vpn");
    setRiskAccepted(link.data?.allow_list_risk_accepted ?? false);
  }, [link.data]);

  const portNumber = Number(port);
  const portValid = Number.isInteger(portNumber) && portNumber >= 1 && portNumber <= 65535;
  const canSave = host.trim() !== "" && portValid && (linkType !== "allow_list" || riskAccepted);

  const onDone = (title: string) => {
    queryClient.invalidateQueries({ queryKey: [CLOUD_LINK_KEY, site.site_id] });
    toast({ title });
    onOpenChange(false);
  };
  const save = useMutation({
    mutationFn: () => cloudLinksApi.put(site.site_id, {
      aggregator_host: host.trim(),
      aggregator_port: portNumber,
      link_type: linkType,
      allow_list_risk_accepted: linkType === "allow_list" && riskAccepted,
    }),
    onSuccess: () => onDone("Cloud link saved"),
    onError: error => toast({ title: "Failed to save the cloud link", description: getErrorMessage(error), variant: "destructive" }),
  });
  const clear = useMutation({
    mutationFn: () => cloudLinksApi.remove(site.site_id),
    onSuccess: () => onDone("Site uses the default aggregator"),
    onError: error => toast({ title: "Failed to remove the cloud link", description: getErrorMessage(error), variant: "destructive" }),
  });

  return (
    <Dialog open onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>Cloud link: {site.name}</DialogTitle>
          <DialogDescription>
            Where PlusDAS reaches this site's aggregator.
            {link.data === null && " No link yet: the site uses the default aggregator."}
          </DialogDescription>
        </DialogHeader>

        {link.isError ? (
          <p className="text-sm text-destructive">{getErrorMessage(link.error)}</p>
        ) : (
          <div className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div className="space-y-1 sm:col-span-2">
                <Label htmlFor="aggregator_host">Aggregator host</Label>
                <Input id="aggregator_host" placeholder="e.g. 10.8.0.12" value={host} onChange={event => setHost(event.target.value)} />
              </div>
              <div className="space-y-1">
                <Label htmlFor="aggregator_port">Port</Label>
                <Input id="aggregator_port" type="number" value={port} onChange={event => setPort(event.target.value)} />
                {!portValid && <p className="text-xs text-destructive">1 to 65535</p>}
              </div>
            </div>

            <div className="space-y-1">
              <Label htmlFor="link_type">Link</Label>
              <Select value={linkType} onValueChange={value => setLinkType(value as CloudLinkType)}>
                <SelectTrigger id="link_type"><SelectValue /></SelectTrigger>
                <SelectContent>
                  {(Object.keys(CLOUD_LINK_TYPE_LABELS) as CloudLinkType[]).map(type => (
                    <SelectItem key={type} value={type}>{CLOUD_LINK_TYPE_LABELS[type]}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-xs text-muted-foreground">{CLOUD_LINK_TYPE_HINTS[linkType]}</p>
            </div>

            {linkType === "allow_list" && (
              <div className="flex items-start gap-2">
                <Checkbox id="allow_list_risk_accepted" checked={riskAccepted} onCheckedChange={checked => setRiskAccepted(checked === true)} />
                <Label htmlFor="allow_list_risk_accepted" className="text-sm font-normal leading-snug">
                  The client accepts that Modbus crosses the internet unencrypted.
                </Label>
              </div>
            )}
          </div>
        )}

        <DialogFooter className="gap-2">
          {link.data && (
            <Button type="button" variant="outline" disabled={clear.isPending} onClick={() => clear.mutate()}>
              Use default aggregator
            </Button>
          )}
          <Button type="button" disabled={!canSave || save.isPending} onClick={() => save.mutate()}>
            {save.isPending ? "Saving..." : "Save"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
