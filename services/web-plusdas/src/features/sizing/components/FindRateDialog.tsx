import { useState } from "react";
import { getErrorMessage } from "@/api/client";
import type { Tariff } from "@/api/types/optimizer";
import type { UtilityRateSearchParams, UtilitySector } from "@/api/types/utilityRates";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { toast } from "@/shared/hooks/useToast";
import { cn } from "@/lib/utils";
import { useTariffMutations, useUtilityRate, useUtilityRateSearch } from "../hooks/useTariffs";
import { groupByUtility } from "../lib/tariffs";
import { TariffDetails } from "./TariffDetails";

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onImported: (tariff: Tariff) => void;
}

const SECTORS: UtilitySector[] = ["Commercial", "Industrial", "Residential"];

/** Find a rate in the Utility Rate Database by address or ZIP, look at it, and import it into
 * the tariff library (a copy: the study keeps its answer when the database changes). */
export function FindRateDialog({ open, onOpenChange, onImported }: Props) {
  const [location, setLocation] = useState("");
  const [sector, setSector] = useState<UtilitySector>("Commercial");
  const [params, setParams] = useState<UtilityRateSearchParams | null>(null);
  const [filter, setFilter] = useState("");
  const [label, setLabel] = useState<string | null>(null);
  const search = useUtilityRateSearch(params);
  const preview = useUtilityRate(label);
  const { importRate } = useTariffMutations();

  const groups = search.data ? groupByUtility(search.data.items, filter) : [];

  const onImport = () => {
    if (!label) return;
    importRate.mutate(label, {
      onSuccess: tariff => {
        toast({ title: `Imported ${tariff.name}` });
        onImported(tariff);
        onOpenChange(false);
      },
      onError: error => toast({ title: "Import failed", description: getErrorMessage(error), variant: "destructive" }),
    });
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>Find a utility rate</DialogTitle>
          <DialogDescription>From OpenEI's Utility Rate Database (US utilities). Search by the site's ZIP code or address.</DialogDescription>
        </DialogHeader>

        <form
          className="flex flex-wrap items-end gap-2"
          onSubmit={event => {
            event.preventDefault();
            if (location.trim()) {
              setLabel(null);
              setParams({ location: location.trim(), sector });
            }
          }}
        >
          <div className="w-full space-y-1 sm:w-56">
            <Label htmlFor="rate-location" className="text-xs text-muted-foreground">ZIP code or address</Label>
            <Input id="rate-location" className="h-8 text-sm" value={location} onChange={event => setLocation(event.target.value)} />
          </div>
          <div className="w-full space-y-1 sm:w-40">
            <Label className="text-xs text-muted-foreground">Sector</Label>
            <Select value={sector} onValueChange={value => setSector(value as UtilitySector)}>
              <SelectTrigger className="h-8 text-sm"><SelectValue /></SelectTrigger>
              <SelectContent>
                {SECTORS.map(item => <SelectItem key={item} value={item}>{item}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
          <Button type="submit" size="sm" disabled={!location.trim() || search.isFetching}>Search</Button>
        </form>

        {search.isError && <p className="text-sm text-destructive">{getErrorMessage(search.error)}</p>}
        {search.data && (
          <div className="space-y-2">
            <Input className="h-8 text-sm" placeholder="Filter by utility or rate name" value={filter} onChange={event => setFilter(event.target.value)} />
            <p className="text-xs text-muted-foreground">
              {search.data.items.length} rates in effect{search.data.truncated ? " (more exist: narrow the search)" : ""}.
            </p>
            <div className="max-h-64 overflow-y-auto rounded-md border">
              {groups.length === 0 && <p className="p-3 text-sm text-muted-foreground">No rates match.</p>}
              {groups.map(([utility, rates]) => (
                <div key={utility}>
                  <p className="sticky top-0 bg-muted px-3 py-1 text-xs font-medium">{utility}</p>
                  {rates.map(rate => (
                    <button
                      key={rate.label}
                      type="button"
                      className={cn("block w-full px-3 py-1.5 text-left text-sm hover:bg-accent", rate.label === label && "bg-accent")}
                      onClick={() => setLabel(rate.label)}
                    >
                      {rate.name}
                      {rate.is_default && <span className="ml-2 text-xs text-muted-foreground">(default)</span>}
                    </button>
                  ))}
                </div>
              ))}
            </div>
          </div>
        )}

        {label && (
          <div className="rounded-md border p-3 text-sm">
            {preview.isLoading && <p className="text-muted-foreground">Loading the rate…</p>}
            {preview.isError && <p className="text-destructive">{getErrorMessage(preview.error)}</p>}
            {preview.data && (
              <div className="space-y-1">
                <p className="font-medium">{preview.data.utility}: {preview.data.name}</p>
                {preview.data.description && <p className="line-clamp-3 text-xs text-muted-foreground">{preview.data.description}</p>}
                <div className="max-h-72 overflow-y-auto pt-2">
                  <TariffDetails charges={preview.data} />
                </div>
                {preview.data.source_url && (
                  <a className="text-xs underline" href={preview.data.source_url} target="_blank" rel="noreferrer">Source</a>
                )}
              </div>
            )}
          </div>
        )}

        <DialogFooter>
          <Button type="button" variant="ghost" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button type="button" disabled={!preview.data || importRate.isPending} onClick={onImport}>Import</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
