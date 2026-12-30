import { useState } from "react";
import { getErrorMessage } from "@/api/client";
import type { Tariff } from "@/api/types/optimizer";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { toast } from "@/shared/hooks/useToast";
import { useTariffMutations } from "../hooks/useTariffs";
import { flatTariffBody } from "../lib/tariffs";

interface Props {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onCreated: (tariff: Tariff) => void;
}

const nonNegative = (text: string) => {
  const value = Number(text.trim());
  return text.trim() !== "" && Number.isFinite(value) && value >= 0 ? value : null;
};

/** A flat tariff typed in (outside the US, or a negotiated rate): one energy price, one demand
 * charge on each month's peak, and an export credit. Saved to the library. */
export function ManualTariffDialog({ open, onOpenChange, onCreated }: Props) {
  const [name, setName] = useState("");
  const [utility, setUtility] = useState("");
  const [demand, setDemand] = useState("");
  const [energy, setEnergy] = useState("");
  const [exportCredit, setExportCredit] = useState("0");
  const { create } = useTariffMutations();

  const demandValue = nonNegative(demand);
  const energyValue = nonNegative(energy);
  const exportValue = nonNegative(exportCredit);
  const valid = name.trim() !== "" && demandValue !== null && energyValue !== null && exportValue !== null;

  const onSave = () => {
    if (!valid) return;
    const body = flatTariffBody({ utility, demandPerKwMonth: demandValue, energyPerKwh: energyValue, exportPerKwh: exportValue });
    create.mutate(
      { name: name.trim(), body },
      {
        onSuccess: tariff => {
          onCreated(tariff);
          onOpenChange(false);
        },
        onError: error => toast({ title: "Not saved", description: getErrorMessage(error), variant: "destructive" }),
      },
    );
  };

  const field = (id: string, label: string, value: string, set: (value: string) => void, decimal = true) => (
    <div className="space-y-1">
      <Label htmlFor={id} className="text-xs text-muted-foreground">{label}</Label>
      <Input id={id} className="h-8 text-sm" inputMode={decimal ? "decimal" : "text"} value={value} onChange={event => set(event.target.value)} />
    </div>
  );

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>Enter a flat tariff</DialogTitle>
          <DialogDescription>The same prices every hour. Peak shaving pays back through the demand charge on each month's highest import.</DialogDescription>
        </DialogHeader>
        <div className="grid gap-3 sm:grid-cols-2">
          {field("manual-tariff-name", "Name", name, setName, false)}
          {field("manual-tariff-utility", "Utility (optional)", utility, setUtility, false)}
          {field("manual-tariff-demand", "Demand charge per kW per month", demand, setDemand)}
          {field("manual-tariff-energy", "Energy price per kWh", energy, setEnergy)}
          {field("manual-tariff-export", "Export credit per kWh", exportCredit, setExportCredit)}
        </div>
        <DialogFooter>
          <Button type="button" variant="ghost" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button type="button" disabled={!valid || create.isPending} onClick={onSave}>Save to library</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
