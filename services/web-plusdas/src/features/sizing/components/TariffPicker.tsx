import { useState } from "react";
import { getErrorMessage } from "@/api/client";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { toast } from "@/shared/hooks/useToast";
import { useTariff, useTariffMutations, useTariffs, useTariffVersion, useUtilityRateStatus } from "../hooks/useTariffs";
import { describeTariff, rateStatusText, type StatusTone } from "../lib/tariffs";
import { FindRateDialog } from "./FindRateDialog";
import { ManualTariffDialog } from "./ManualTariffDialog";
import { TariffDetails } from "./TariffDetails";

interface Props {
  tariffId: number | null;
  version: number | null;
  onChange: (tariffId: number | null, version: number | null) => void;
}

const TONE_CLASS: Record<StatusTone, string> = {
  ok: "border-emerald-500/40 text-emerald-700 dark:text-emerald-400",
  warning: "border-amber-500/40 text-amber-700 dark:text-amber-400",
  error: "border-red-500/40 text-red-700 dark:text-red-400",
};

/** Picks a version of a library tariff for the study: one imported from the rate database, or
 * a flat one typed in. Shows what it charges, whether the rate database still has it current,
 * and offers the newer version when there is one. */
export function TariffPicker({ tariffId, version, onChange }: Props) {
  const tariffs = useTariffs();
  const tariff = useTariff(tariffId);
  const urdbLabel = tariff.data?.source === "urdb" ? tariff.data.urdb_label : null;
  const status = useUtilityRateStatus(urdbLabel);
  // The values of the version this study uses, which may be older than the current one.
  const pinned = useTariffVersion(tariffId, version);
  const { refresh, remove } = useTariffMutations();
  const [findOpen, setFindOpen] = useState(false);
  const [manualOpen, setManualOpen] = useState(false);

  const picked = tariff.data;
  const latest = picked?.current_version ?? null;
  const statusText = status.data ? rateStatusText(status.data) : null;
  const successor = status.data?.superseded_by?.[0] ?? null;

  const onRefresh = () => {
    if (!picked || !urdbLabel) return;
    const label = successor?.label ?? urdbLabel;
    refresh.mutate(
      { tariffId: picked.id, label },
      {
        onSuccess: updated => {
          const changed = updated.current_version !== picked.current_version;
          toast({ title: changed ? `Version ${updated.current_version} stored` : "No change in the rate database" });
          if (changed) onChange(updated.id, updated.current_version);
        },
        onError: error => toast({ title: "Refresh failed", description: getErrorMessage(error), variant: "destructive" }),
      },
    );
  };

  const onDelete = () => {
    if (!picked) return;
    remove.mutate(picked.id, {
      onSuccess: () => onChange(null, null),
      onError: error => toast({ title: "Not deleted", description: getErrorMessage(error), variant: "destructive" }),
    });
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-end gap-2">
        <div className="w-full space-y-1 sm:w-80">
          <Label className="text-xs text-muted-foreground">Tariff from the library</Label>
          <Select
            value={tariffId === null ? "" : String(tariffId)}
            onValueChange={value => {
              const chosen = tariffs.data?.find(item => item.id === Number(value));
              if (chosen) onChange(chosen.id, chosen.current_version);
            }}
          >
            <SelectTrigger className="h-8 text-sm">
              <SelectValue placeholder={tariffs.isLoading ? "Loading…" : "Pick a tariff"} />
            </SelectTrigger>
            <SelectContent>
              {(tariffs.data ?? []).map(item => (
                <SelectItem key={item.id} value={String(item.id)}>{item.name}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <Button type="button" size="sm" variant="outline" onClick={() => setFindOpen(true)}>Find a utility rate</Button>
        <Button type="button" size="sm" variant="ghost" onClick={() => setManualOpen(true)}>Enter a flat tariff</Button>
      </div>

      {picked && (
        <div className="space-y-2 rounded-md border p-3 text-sm">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-medium">{picked.utility || picked.name}</span>
            <span className="text-muted-foreground">{picked.rate_name}</span>
            <Badge variant="outline">version {version ?? "?"}</Badge>
            {statusText && <Badge variant="outline" className={TONE_CLASS[statusText.tone]}>{statusText.text}</Badge>}
            {status.isError && <Badge variant="outline">Rate database status unknown</Badge>}
          </div>
          <ul className="list-disc space-y-0.5 pl-5 text-xs text-muted-foreground">
            {describeTariff(pinned.data?.body ?? picked.body).map(line => <li key={line}>{line}</li>)}
          </ul>
          {pinned.data && (
            <Collapsible>
              <CollapsibleTrigger asChild>
                <Button type="button" variant="link" size="sm" className="h-auto p-0 text-xs">Show the rates (version {pinned.data.version})</Button>
              </CollapsibleTrigger>
              <CollapsibleContent className="pt-3">
                <TariffDetails charges={pinned.data.body} />
                {pinned.data.body.urdb && (
                  <p className="mt-3 text-xs text-muted-foreground">
                    From the Utility Rate Database, rate {pinned.data.body.urdb.label}
                    {pinned.data.body.urdb.start_date ? `, effective ${pinned.data.body.urdb.start_date.slice(0, 10)}` : ""}
                    {pinned.data.body.urdb.end_date ? ` to ${pinned.data.body.urdb.end_date.slice(0, 10)}` : ""}, fetched {pinned.data.body.urdb.fetched_at.slice(0, 10)}.{" "}
                    {pinned.data.body.urdb.source_url && <a className="underline" href={pinned.data.body.urdb.source_url} target="_blank" rel="noreferrer">Utility's tariff sheet</a>}
                  </p>
                )}
                <p className="mt-1 text-xs text-muted-foreground">Version {pinned.data.version}: {pinned.data.note}</p>
              </CollapsibleContent>
            </Collapsible>
          )}
          {latest !== null && version !== null && version < latest && (
            <p className="text-xs">
              This study uses version {version}; version {latest} is newer.{" "}
              <Button type="button" variant="link" size="sm" className="h-auto p-0 text-xs" onClick={() => onChange(picked.id, latest)}>Use version {latest}</Button>
            </p>
          )}
          <div className="flex flex-wrap gap-2">
            {urdbLabel && (
              <Button type="button" size="sm" variant="outline" disabled={refresh.isPending} onClick={onRefresh}>
                {successor ? `Update to ${successor.name}` : "Refresh from the rate database"}
              </Button>
            )}
            <Button type="button" size="sm" variant="ghost" disabled={remove.isPending} onClick={onDelete}>Delete from library</Button>
          </div>
        </div>
      )}

      <FindRateDialog open={findOpen} onOpenChange={setFindOpen} onImported={imported => onChange(imported.id, imported.current_version)} />
      <ManualTariffDialog open={manualOpen} onOpenChange={setManualOpen} onCreated={created => onChange(created.id, created.current_version)} />
    </div>
  );
}
