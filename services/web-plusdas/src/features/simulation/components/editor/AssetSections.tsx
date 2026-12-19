import { useState } from "react";
import { Plus } from "lucide-react";
import type { BessConfig, LoadConfig, ModbusLayout, PvConfig, SiteConfig } from "@/api/types/powerflow";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { toast } from "@/shared/hooks/useToast";
import { useDraftField, useSiteEditor } from "../../hooks/useSiteDraft";
import {
  addAsset,
  COLLECTORS_SECTION_ID,
  DEFAULT_COLLECTOR_ID,
  idProblem,
  isStored,
  metersOf,
  newAsset,
  newCollector,
  newMeter,
  POI_BUS_ID,
  removeAsset,
  removeMeter,
  renameAsset,
  renameMeter,
  resolveSlots,
  setAt,
  slotRegisters,
  unmeteredTransformers,
  type DraftPath,
} from "../../lib/siteDraft";
import { ProfileRow } from "../profiles/ProfileRow";
import {
  BreakerField,
  EditorSection,
  FieldGroup,
  ItemCard,
  NumberField,
  SelectField,
  SlotField,
  TextField,
  TransformerFields,
  type Option,
} from "./fields";
import { IdField } from "./IdField";

// The editor's asset sections: BESS, PV, loads and feeder meters. Adding one starts from
// powerflow's reference ratings (GET /sites/{name}/asset-defaults) with a free id and Modbus slot.
// Removing an asset removes its feeder meter too, after asking.

type AssetGroup = "bess" | "pv" | "loads";

const NEW_COLLECTOR = "__new_collector__";
const PRIORITY_OPTIONS: Option[] = [
  { value: "p", label: "Active power (P) first" },
  { value: "q", label: "Reactive power (Q) first" },
];
const PV_SOURCE_OPTIONS: Option[] = [
  { value: "ac_kw", label: "AC power profile (p_kw)" },
  { value: "irradiance", label: "Irradiance profile (ghi_wm2)" },
];

/** "Modbus 1200": where the item's registers start ("Modbus …" until powerflow sent its layout). */
function slotBadge(draft: SiteConfig, layout: ModbusLayout | undefined, group: AssetGroup | "meters", id: string): string {
  if (!layout) return "Modbus …";
  const slot = resolveSlots(draft, group, layout).get(id);
  return slot === undefined ? "no slot" : `Modbus ${slotRegisters(layout, group, slot)[0]}`;
}

/** The collector dropdown, with "+ New collector": adds one, connects the asset to it and shows
 * the Collectors section (where its feeder is set). */
function CollectorField({ path }: { path: DraftPath }) {
  const { draft, setDraft } = useSiteEditor();
  const options: Option[] = [
    ...(draft.collectors ?? []).map((collector) => ({ value: collector.id, label: collector.id })),
    { value: NEW_COLLECTOR, label: "+ New collector…" },
  ];
  const addAndConnect = (choice: string) => {
    if (choice !== NEW_COLLECTOR) return false;
    const collector = newCollector(draft);
    setDraft((current) => setAt({ ...current, collectors: [...(current.collectors ?? []), collector] }, path, collector.id));
    toast({ title: `Added collector ${collector.id}`, description: "Set its feeder line in Collectors." });
    window.setTimeout(() => document.getElementById(COLLECTORS_SECTION_ID)?.scrollIntoView?.({ behavior: "smooth" }), 0);
    return true;
  };
  return <SelectField path={path} label="Collector" options={options} fallback={DEFAULT_COLLECTOR_ID} onSelect={addAndConnect} />;
}

/** Charge + discharge efficiencies, or one round-trip efficiency split evenly. */
function EfficiencyFields({ path }: { path: DraftPath }) {
  const { value, set } = useDraftField(path);
  const efficiency = (value ?? {}) as { charge?: number | null; discharge?: number | null; round_trip?: number | null };
  const roundTrip = efficiency.round_trip != null;
  const switchId = `site-${path.join(".")}-round-trip`;
  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2">
        <Switch
          id={switchId}
          checked={roundTrip}
          onCheckedChange={(on) =>
            set(
              on
                ? { charge: null, discharge: null, round_trip: (efficiency.charge ?? 0.95) * (efficiency.discharge ?? 0.95) }
                : { charge: Math.sqrt(efficiency.round_trip ?? 0.9025), discharge: Math.sqrt(efficiency.round_trip ?? 0.9025), round_trip: null },
            )
          }
        />
        <Label htmlFor={switchId}>One round-trip efficiency</Label>
      </div>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        {roundTrip ? (
          <NumberField path={[...path, "round_trip"]} label="Round trip" unit="0–1" step={0.01} min={0} />
        ) : (
          <>
            <NumberField path={[...path, "charge"]} label="Charge" unit="0–1" step={0.01} min={0} />
            <NumberField path={[...path, "discharge"]} label="Discharge" unit="0–1" step={0.01} min={0} />
          </>
        )}
      </div>
    </div>
  );
}

/** Remove an asset; one with a feeder meter asks first (the meter goes with it). */
function useAssetRemoval() {
  const { draft, setDraft } = useSiteEditor();
  const [pending, setPending] = useState<{ group: AssetGroup; id: string; meters: string[] } | null>(null);
  const request = (group: AssetGroup, id: string) => {
    const meters = metersOf(draft, id).map((meter) => meter.id);
    if (meters.length === 0) setDraft((current) => removeAsset(current, group, id));
    else setPending({ group, id, meters });
  };
  const dialog = (
    <AlertDialog open={pending !== null} onOpenChange={(open) => !open && setPending(null)}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Remove {pending?.id} and its meter?</AlertDialogTitle>
          <AlertDialogDescription>
            {pending?.id} has the feeder meter {pending?.meters.join(", ")}, which can't stay without it. Both are removed
            from the draft; nothing changes until you save.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <AlertDialogAction
            onClick={() => {
              if (pending) setDraft((current) => removeAsset(current, pending.group, pending.id));
              setPending(null);
            }}
          >
            Remove both
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
  return { request, dialog };
}

function AddButton({ group, label }: { group: AssetGroup; label: string }) {
  const { draft, setDraft, defaults } = useSiteEditor();
  const add = () => {
    const asset = defaults ? newAsset(draft, group, defaults) : null;
    if (!asset) {
      toast({ title: `Can't add another ${label}`, description: "Its Modbus group is full (10 devices) or no profile exists." });
      return;
    }
    setDraft((current) => addAsset(current, group, asset));
  };
  return (
    <Button
      type="button"
      size="sm"
      variant="outline"
      className="gap-1"
      disabled={!defaults}
      title={defaults ? undefined : "Loading powerflow's starting values"}
      onClick={add}
    >
      <Plus className="h-4 w-4" /> Add {label}
    </Button>
  );
}

function AssetIdField({ group, id, label }: { group: AssetGroup; id: string; label: string }) {
  const { draft, stored, setDraft } = useSiteEditor();
  return (
    <IdField
      label={label}
      id={id}
      fixed={isStored(stored, group, id)}
      problem={(candidate) => idProblem(draft, group, candidate, id)}
      onRename={(to) => setDraft((current) => renameAsset(current, group, id, to))}
    />
  );
}

export function BessSection() {
  const { draft, stored, defaults } = useSiteEditor();
  const removal = useAssetRemoval();
  const items: BessConfig[] = draft.bess ?? [];
  return (
    <EditorSection
      id="editor-bess"
      title="BESS"
      description="Battery energy storage: inverter, battery and the step-up transformer to its collector."
      action={<AddButton group="bess" label="BESS" />}
    >
      {items.length === 0 && <p className="text-sm text-muted-foreground">No BESS.</p>}
      {items.map((bess, index) => (
        <ItemCard
          key={bess.id}
          itemKey={`bess:${bess.id}`}
          title={bess.name ? `${bess.name} (${bess.id})` : bess.id}
          badges={[slotBadge(draft, defaults?.modbus_layout, "bess", bess.id), bess.collector ?? DEFAULT_COLLECTOR_ID]}
          errorPath={["bess", index]}
          removeLabel={`Remove BESS ${bess.id}`}
          onRemove={() => removal.request("bess", bess.id)}
          defaultOpen={!isStored(stored, "bess", bess.id)}
        >
          <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
            <AssetIdField group="bess" id={bess.id} label={`BESS ${bess.id}`} />
            <TextField path={["bess", index, "name"]} label="Name" placeholder={bess.id} />
            <CollectorField path={["bess", index, "collector"]} />
            <SlotField group="bess" index={index} id={bess.id} />
          </div>
          <FieldGroup title="Inverter">
            <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
              <NumberField path={["bess", index, "inverter", "s_rated_kva"]} label="Rating" unit="kVA" min={0} />
              <NumberField path={["bess", index, "inverter", "p_discharge_max_kw"]} label="Max discharge" unit="kW" min={0} />
              <NumberField path={["bess", index, "inverter", "p_charge_max_kw"]} label="Max charge" unit="kW" min={0} />
              <NumberField path={["bess", index, "inverter", "v_lv_kv"]} label="LV voltage" unit="kV" min={0} optional />
              <NumberField path={["bess", index, "inverter", "ramp_kw_per_s"]} label="Ramp (empty = unlimited)" unit="kW/s" min={0} optional />
              <SelectField path={["bess", index, "inverter", "priority"]} label="Priority at the kVA limit" options={PRIORITY_OPTIONS} fallback="p" />
            </div>
          </FieldGroup>
          <FieldGroup title="Battery">
            <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
              <NumberField path={["bess", index, "battery", "capacity_kwh"]} label="Capacity" unit="kWh" min={0} />
              <NumberField path={["bess", index, "battery", "soc_min_pct"]} label="SOC min" unit="%" min={0} optional />
              <NumberField path={["bess", index, "battery", "soc_max_pct"]} label="SOC max" unit="%" min={0} optional />
              <NumberField path={["bess", index, "battery", "soc_initial_pct"]} label="SOC at start" unit="%" min={0} optional />
              <NumberField path={["bess", index, "battery", "aux_load_kw"]} label="Aux load" unit="kW" min={0} optional />
            </div>
            <EfficiencyFields path={["bess", index, "battery", "efficiency"]} />
          </FieldGroup>
          <FieldGroup title="Step-up transformer">
            <TransformerFields path={["bess", index, "transformer"]} />
          </FieldGroup>
          <BreakerField path={["bess", index]} />
        </ItemCard>
      ))}
      {removal.dialog}
    </EditorSection>
  );
}

export function PvSection() {
  const { draft, stored, setDraft, pvScenarios, defaults } = useSiteEditor();
  const removal = useAssetRemoval();
  const items: PvConfig[] = draft.pv ?? [];
  return (
    <EditorSection
      id="editor-pv"
      title="PV"
      description="PV plants: DC size and losses, the inverter, the availability profile and the step-up transformer."
      action={<AddButton group="pv" label="PV" />}
    >
      {items.length === 0 && <p className="text-sm text-muted-foreground">No PV.</p>}
      {items.map((pv, index) => (
        <ItemCard
          key={pv.id}
          itemKey={`pv:${pv.id}`}
          title={pv.name ? `${pv.name} (${pv.id})` : pv.id}
          badges={[slotBadge(draft, defaults?.modbus_layout, "pv", pv.id), pv.collector ?? DEFAULT_COLLECTOR_ID]}
          errorPath={["pv", index]}
          removeLabel={`Remove PV ${pv.id}`}
          onRemove={() => removal.request("pv", pv.id)}
          defaultOpen={!isStored(stored, "pv", pv.id)}
        >
          <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
            <AssetIdField group="pv" id={pv.id} label={`PV ${pv.id}`} />
            <TextField path={["pv", index, "name"]} label="Name" placeholder={pv.id} />
            <CollectorField path={["pv", index, "collector"]} />
            <SlotField group="pv" index={index} id={pv.id} />
          </div>
          <FieldGroup title="Array and inverter">
            <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
              <NumberField path={["pv", index, "dc_kwp"]} label="DC size" unit="kWp" min={0} />
              <NumberField path={["pv", index, "loss_factor"]} label="Losses before AC" unit="0–1" step={0.01} min={0} optional />
              <NumberField path={["pv", index, "inverter", "s_rated_kva"]} label="Inverter rating" unit="kVA" min={0} />
              <NumberField path={["pv", index, "inverter", "p_max_kw"]} label="Max AC power" unit="kW" min={0} />
              <NumberField path={["pv", index, "inverter", "v_lv_kv"]} label="LV voltage" unit="kV" min={0} optional />
              <SelectField path={["pv", index, "inverter", "priority"]} label="Priority at the kVA limit" options={PRIORITY_OPTIONS} fallback="p" />
            </div>
          </FieldGroup>
          <FieldGroup title="Availability">
            <SelectField path={["pv", index, "availability", "source"]} label="Profile kind" options={PV_SOURCE_OPTIONS} fallback="ac_kw" />
            <ProfileRow
              label={`PV ${pv.name ?? pv.id} (${pv.availability.source ?? "ac_kw"})`}
              choice={{ scenario: pv.availability.scenario, scale: pv.availability.scale ?? 1 }}
              scenarios={pvScenarios}
              onChange={(choice) => setDraft((current) => setAt(current, ["pv", index, "availability"], { ...pv.availability, ...choice }))}
            />
          </FieldGroup>
          <FieldGroup title="Step-up transformer">
            <TransformerFields path={["pv", index, "transformer"]} />
          </FieldGroup>
          <BreakerField path={["pv", index]} />
        </ItemCard>
      ))}
      {removal.dialog}
    </EditorSection>
  );
}

export function LoadsSection() {
  const { draft, stored, setDraft, loadScenarios, defaults } = useSiteEditor();
  const removal = useAssetRemoval();
  const items: LoadConfig[] = draft.loads ?? [];
  const busOptions: Option[] = [
    { value: POI_BUS_ID, label: "POI bus" },
    ...(draft.collectors ?? []).map((collector) => ({ value: collector.id, label: collector.id })),
  ];
  const setLoad = (index: number, field: string, value: unknown) => setDraft((current) => setAt(current, ["loads", index, field], value));
  const loadTransformer = () => {
    const template = defaults?.bess?.transformer;
    return template ? { ...structuredClone(template), vn_hv_kv: draft.grid?.vn_kv ?? template.vn_hv_kv } : null;
  };
  return (
    <EditorSection
      id="editor-loads"
      title="Loads"
      description="Site loads on the POI bus or a collector, following a load profile, optionally behind their own transformer."
      action={<AddButton group="loads" label="load" />}
    >
      {items.length === 0 && <p className="text-sm text-muted-foreground">No loads.</p>}
      {items.map((load, index) => (
        <ItemCard
          key={load.id}
          itemKey={`load:${load.id}`}
          title={load.name ? `${load.name} (${load.id})` : load.id}
          badges={[slotBadge(draft, defaults?.modbus_layout, "loads", load.id), load.bus ?? POI_BUS_ID]}
          errorPath={["loads", index]}
          removeLabel={`Remove load ${load.id}`}
          onRemove={() => removal.request("loads", load.id)}
          defaultOpen={!isStored(stored, "loads", load.id)}
        >
          <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
            <AssetIdField group="loads" id={load.id} label={`Load ${load.id}`} />
            <TextField path={["loads", index, "name"]} label="Name" placeholder={load.id} />
            <SelectField path={["loads", index, "bus"]} label="Connected to" options={busOptions} fallback={POI_BUS_ID} />
            <SlotField group="loads" index={index} id={load.id} />
          </div>
          <FieldGroup title="Profile">
            <ProfileRow
              label={`Load ${load.name ?? load.id}`}
              choice={{ scenario: load.profile.scenario, scale: load.profile.scale ?? 1 }}
              scenarios={loadScenarios}
              onChange={(choice) => setLoad(index, "profile", { ...load.profile, ...choice })}
            />
            <div className="flex items-center gap-2">
              <Switch
                id={`load-noise-${load.id}`}
                checked={Boolean(load.noise)}
                onCheckedChange={(on) => setLoad(index, "noise", on ? { p_std_pct: 1, q_std_pct: 1 } : null)}
              />
              <Label htmlFor={`load-noise-${load.id}`}>Random noise on P and Q</Label>
            </div>
            {load.noise && (
              <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                <NumberField path={["loads", index, "noise", "p_std_pct"]} label="P noise (1 σ)" unit="%" min={0} optional />
                <NumberField path={["loads", index, "noise", "q_std_pct"]} label="Q noise (1 σ)" unit="%" min={0} optional />
              </div>
            )}
          </FieldGroup>
          <FieldGroup title="Transformer">
            <div className="flex items-center gap-2">
              <Switch
                id={`load-transformer-${load.id}`}
                checked={Boolean(load.transformer)}
                disabled={!load.transformer && !defaults?.bess}
                onCheckedChange={(on) => setLoad(index, "transformer", on ? loadTransformer() : null)}
              />
              <Label htmlFor={`load-transformer-${load.id}`}>Behind its own transformer</Label>
            </div>
            {load.transformer && <TransformerFields path={["loads", index, "transformer"]} />}
          </FieldGroup>
          <BreakerField path={["loads", index]} label="Breaker closed at start" />
        </ItemCard>
      ))}
      {removal.dialog}
    </EditorSection>
  );
}

export function MetersSection() {
  const { draft, stored, setDraft, defaults } = useSiteEditor();
  const layout = defaults?.modbus_layout;
  const meters = draft.meters ?? [];
  const canAdd = layout !== undefined && newMeter(draft, layout) !== null;
  return (
    <EditorSection
      id="editor-meters"
      title="Feeder meters"
      description="A meter on the HV side of a BESS, PV or load transformer (the POI meter is always there)."
      action={
        <Button
          type="button"
          size="sm"
          variant="outline"
          className="gap-1"
          disabled={!canAdd}
          title={canAdd ? undefined : "Every transformer has a meter, or the meter group is full"}
          onClick={() =>
            setDraft((current) => {
              const meter = layout ? newMeter(current, layout) : null;
              return meter ? { ...current, meters: [...(current.meters ?? []), meter] } : current;
            })
          }
        >
          <Plus className="h-4 w-4" /> Add meter
        </Button>
      }
    >
      {meters.length === 0 && <p className="text-sm text-muted-foreground">No feeder meters.</p>}
      {meters.map((meter, index) => {
        const targets = [meter.transformer, ...unmeteredTransformers(draft, meter.transformer).filter((id) => id !== meter.transformer)];
        return (
          <ItemCard
            key={meter.id}
            itemKey={`meter:${meter.id}`}
            title={meter.name ? `${meter.name} (${meter.id})` : meter.id}
            badges={[slotBadge(draft, defaults?.modbus_layout, "meters", meter.id), `on ${meter.transformer}`]}
            errorPath={["meters", index]}
            removeLabel={`Remove meter ${meter.id}`}
            onRemove={() => setDraft((current) => removeMeter(current, meter.id))}
            defaultOpen={!isStored(stored, "meters", meter.id)}
          >
            <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
              <IdField
                label={`Meter ${meter.id}`}
                id={meter.id}
                fixed={isStored(stored, "meters", meter.id)}
                problem={(candidate) => idProblem(draft, "meters", candidate, meter.id)}
                onRename={(to) => setDraft((current) => renameMeter(current, meter.id, to))}
              />
              <TextField path={["meters", index, "name"]} label="Name" placeholder={meter.id} />
              <SelectField
                path={["meters", index, "transformer"]}
                label="Meters the transformer of"
                options={targets.map((id) => ({ value: id, label: id }))}
              />
              <SlotField group="meters" index={index} id={meter.id} />
            </div>
          </ItemCard>
        );
      })}
    </EditorSection>
  );
}
