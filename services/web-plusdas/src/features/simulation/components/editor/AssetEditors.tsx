import { useState } from "react";
import { Gauge, Plus } from "lucide-react";
import type { ModbusLayout, SiteConfig } from "@/api/types/powerflow";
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
import { useAddElement } from "../../hooks/useAddElement";
import { useDraftField, useSiteEditor } from "../../hooks/useSiteDraft";
import type { AssetSelectionKind } from "../../lib/editorSelection";
import {
  DEFAULT_COLLECTOR_ID,
  idProblem,
  isStored,
  metersOf,
  newCollector,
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
  FieldGroup,
  InspectorPanel,
  NumberField,
  SelectField,
  SlotField,
  TextField,
  TransformerFields,
  type Option,
} from "./fields";
import { IdField } from "./IdField";

// The editor panel for one BESS, PV, load or feeder meter (picked on the diagram). Removing an
// asset removes its feeder meter too, after asking.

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
function slotBadge(draft: SiteConfig, layout: ModbusLayout | undefined, group: AssetSelectionKind | "meters", id: string): string {
  if (!layout) return "Modbus …";
  const slot = resolveSlots(draft, group, layout).get(id);
  return slot === undefined ? "no slot" : `Modbus ${slotRegisters(layout, group, slot)[0]}`;
}

const titleOf = (kind: string, item: { id: string; name?: string | null }) =>
  `${kind} ${item.name ? `${item.name} (${item.id})` : item.id}`;

/** The collector dropdown, with "+ New collector": adds one and connects the asset to it. */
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
    toast({ title: `Added collector ${collector.id}`, description: "Click its bus on the diagram to set its feeder line." });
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
      <div className="grid grid-cols-2 gap-3">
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
  const { draft, setDraft, select } = useSiteEditor();
  const [pending, setPending] = useState<{ kind: AssetSelectionKind; id: string; meters: string[] } | null>(null);
  const remove = (kind: AssetSelectionKind, id: string) => {
    setDraft((current) => removeAsset(current, kind, id));
    select(null);
  };
  const request = (kind: AssetSelectionKind, id: string) => {
    const meters = metersOf(draft, id).map((meter) => meter.id);
    if (meters.length === 0) remove(kind, id);
    else setPending({ kind, id, meters });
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
              if (pending) remove(pending.kind, pending.id);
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

function AssetIdField({ kind, id, label }: { kind: AssetSelectionKind; id: string; label: string }) {
  const { draft, stored, setDraft, select } = useSiteEditor();
  return (
    <IdField
      label={label}
      id={id}
      fixed={isStored(stored, kind, id)}
      problem={(candidate) => idProblem(draft, kind, candidate, id)}
      onRename={(to) => {
        setDraft((current) => renameAsset(current, kind, id, to));
        select({ kind, id: to });
      }}
    />
  );
}

/** The asset's feeder meter: open it, or add one on its transformer. */
function FeederMeterRow({ assetId, hasTransformer }: { assetId: string; hasTransformer: boolean }) {
  const { draft, select } = useSiteEditor();
  const { addMeter, ready } = useAddElement();
  const meter = metersOf(draft, assetId)[0];
  return (
    <FieldGroup title="Feeder meter">
      {meter ? (
        <Button type="button" size="sm" variant="outline" className="gap-2" onClick={() => select({ kind: "meter", id: meter.id })}>
          <Gauge className="h-4 w-4" /> Edit meter {meter.id}
        </Button>
      ) : hasTransformer ? (
        <Button
          type="button"
          size="sm"
          variant="outline"
          className="gap-2"
          disabled={!ready}
          onClick={() => {
            if (!addMeter(assetId)) toast({ title: "Can't add a meter", description: "The meter group is full (9 feeder meters)." });
          }}
        >
          <Plus className="h-4 w-4" /> Add feeder meter
        </Button>
      ) : (
        <p className="text-sm text-muted-foreground">Only an asset behind its own transformer can have a feeder meter.</p>
      )}
    </FieldGroup>
  );
}

export function BessEditor({ id }: { id: string }) {
  const { draft, defaults } = useSiteEditor();
  const removal = useAssetRemoval();
  const index = (draft.bess ?? []).findIndex((bess) => bess.id === id);
  const bess = draft.bess?.[index];
  if (!bess) return null;
  return (
    <InspectorPanel
      itemKey={`bess:${id}`}
      title={titleOf("BESS", bess)}
      badges={[slotBadge(draft, defaults?.modbus_layout, "bess", id), bess.collector ?? DEFAULT_COLLECTOR_ID]}
      errorPath={["bess", index]}
      removeLabel={`Remove BESS ${id}`}
      onRemove={() => removal.request("bess", id)}
    >
      <div className="grid grid-cols-2 gap-3">
        <AssetIdField kind="bess" id={id} label={`BESS ${id}`} />
        <TextField path={["bess", index, "name"]} label="Name" placeholder={id} />
        <CollectorField path={["bess", index, "collector"]} />
        <SlotField group="bess" index={index} id={id} />
      </div>
      <FieldGroup title="Inverter">
        <div className="grid grid-cols-2 gap-3">
          <NumberField path={["bess", index, "inverter", "s_rated_kva"]} label="Rating" unit="kVA" min={0} />
          <NumberField path={["bess", index, "inverter", "p_discharge_max_kw"]} label="Max discharge" unit="kW" min={0} />
          <NumberField path={["bess", index, "inverter", "p_charge_max_kw"]} label="Max charge" unit="kW" min={0} />
          <NumberField path={["bess", index, "inverter", "v_lv_kv"]} label="LV voltage" unit="kV" min={0} optional />
          <NumberField path={["bess", index, "inverter", "ramp_kw_per_s"]} label="Ramp (empty = unlimited)" unit="kW/s" min={0} optional />
          <SelectField path={["bess", index, "inverter", "priority"]} label="Priority at the kVA limit" options={PRIORITY_OPTIONS} fallback="p" />
        </div>
      </FieldGroup>
      <FieldGroup title="Battery">
        <div className="grid grid-cols-2 gap-3">
          <NumberField path={["bess", index, "battery", "capacity_kwh"]} label="Capacity" unit="kWh" min={0} />
          <NumberField path={["bess", index, "battery", "aux_load_kw"]} label="Aux load" unit="kW" min={0} optional />
          <NumberField path={["bess", index, "battery", "soc_min_pct"]} label="SOC min" unit="%" min={0} optional />
          <NumberField path={["bess", index, "battery", "soc_max_pct"]} label="SOC max" unit="%" min={0} optional />
          <NumberField path={["bess", index, "battery", "soc_initial_pct"]} label="SOC at start" unit="%" min={0} optional />
        </div>
        <EfficiencyFields path={["bess", index, "battery", "efficiency"]} />
      </FieldGroup>
      <FieldGroup title="Step-up transformer">
        <TransformerFields path={["bess", index, "transformer"]} />
      </FieldGroup>
      <FeederMeterRow assetId={id} hasTransformer />
      <BreakerField path={["bess", index]} />
      {removal.dialog}
    </InspectorPanel>
  );
}

export function PvEditor({ id }: { id: string }) {
  const { draft, setDraft, pvScenarios, defaults } = useSiteEditor();
  const removal = useAssetRemoval();
  const index = (draft.pv ?? []).findIndex((pv) => pv.id === id);
  const pv = draft.pv?.[index];
  if (!pv) return null;
  return (
    <InspectorPanel
      itemKey={`pv:${id}`}
      title={titleOf("PV", pv)}
      badges={[slotBadge(draft, defaults?.modbus_layout, "pv", id), pv.collector ?? DEFAULT_COLLECTOR_ID]}
      errorPath={["pv", index]}
      removeLabel={`Remove PV ${id}`}
      onRemove={() => removal.request("pv", id)}
    >
      <div className="grid grid-cols-2 gap-3">
        <AssetIdField kind="pv" id={id} label={`PV ${id}`} />
        <TextField path={["pv", index, "name"]} label="Name" placeholder={id} />
        <CollectorField path={["pv", index, "collector"]} />
        <SlotField group="pv" index={index} id={id} />
      </div>
      <FieldGroup title="Array and inverter">
        <div className="grid grid-cols-2 gap-3">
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
          label={`PV ${pv.name ?? id} (${pv.availability.source ?? "ac_kw"})`}
          choice={{ scenario: pv.availability.scenario, scale: pv.availability.scale ?? 1 }}
          scenarios={pvScenarios}
          onChange={(choice) => setDraft((current) => setAt(current, ["pv", index, "availability"], { ...pv.availability, ...choice }))}
        />
      </FieldGroup>
      <FieldGroup title="Step-up transformer">
        <TransformerFields path={["pv", index, "transformer"]} />
      </FieldGroup>
      <FeederMeterRow assetId={id} hasTransformer />
      <BreakerField path={["pv", index]} />
      {removal.dialog}
    </InspectorPanel>
  );
}

export function LoadEditor({ id }: { id: string }) {
  const { draft, setDraft, loadScenarios, defaults } = useSiteEditor();
  const removal = useAssetRemoval();
  const index = (draft.loads ?? []).findIndex((load) => load.id === id);
  const load = draft.loads?.[index];
  if (!load) return null;
  const busOptions: Option[] = [
    { value: POI_BUS_ID, label: "POI bus" },
    ...(draft.collectors ?? []).map((collector) => ({ value: collector.id, label: collector.id })),
  ];
  const setLoad = (field: string, value: unknown) => setDraft((current) => setAt(current, ["loads", index, field], value));
  const loadTransformer = () => {
    const template = defaults?.bess?.transformer;
    return template ? { ...structuredClone(template), vn_hv_kv: draft.grid?.vn_kv ?? template.vn_hv_kv } : null;
  };
  return (
    <InspectorPanel
      itemKey={`loads:${id}`}
      title={titleOf("Load", load)}
      badges={[slotBadge(draft, defaults?.modbus_layout, "loads", id), load.bus ?? POI_BUS_ID]}
      errorPath={["loads", index]}
      removeLabel={`Remove load ${id}`}
      onRemove={() => removal.request("loads", id)}
    >
      <div className="grid grid-cols-2 gap-3">
        <AssetIdField kind="loads" id={id} label={`Load ${id}`} />
        <TextField path={["loads", index, "name"]} label="Name" placeholder={id} />
        <SelectField path={["loads", index, "bus"]} label="Connected to" options={busOptions} fallback={POI_BUS_ID} />
        <SlotField group="loads" index={index} id={id} />
      </div>
      <FieldGroup title="Profile">
        <ProfileRow
          label={`Load ${load.name ?? id}`}
          choice={{ scenario: load.profile.scenario, scale: load.profile.scale ?? 1 }}
          scenarios={loadScenarios}
          onChange={(choice) => setLoad("profile", { ...load.profile, ...choice })}
        />
        <div className="flex items-center gap-2">
          <Switch
            id={`load-noise-${id}`}
            checked={Boolean(load.noise)}
            onCheckedChange={(on) => setLoad("noise", on ? { p_std_pct: 1, q_std_pct: 1 } : null)}
          />
          <Label htmlFor={`load-noise-${id}`}>Random noise on P and Q</Label>
        </div>
        {load.noise && (
          <div className="grid grid-cols-2 gap-3">
            <NumberField path={["loads", index, "noise", "p_std_pct"]} label="P noise (1 σ)" unit="%" min={0} optional />
            <NumberField path={["loads", index, "noise", "q_std_pct"]} label="Q noise (1 σ)" unit="%" min={0} optional />
          </div>
        )}
      </FieldGroup>
      <FieldGroup title="Transformer">
        <div className="flex items-center gap-2">
          <Switch
            id={`load-transformer-${id}`}
            checked={Boolean(load.transformer)}
            disabled={!load.transformer && !defaults?.bess}
            onCheckedChange={(on) => setLoad("transformer", on ? loadTransformer() : null)}
          />
          <Label htmlFor={`load-transformer-${id}`}>Behind its own transformer</Label>
        </div>
        {load.transformer && <TransformerFields path={["loads", index, "transformer"]} />}
      </FieldGroup>
      <FeederMeterRow assetId={id} hasTransformer={Boolean(load.transformer)} />
      <BreakerField path={["loads", index]} label="Breaker closed at start" />
      {removal.dialog}
    </InspectorPanel>
  );
}

export function MeterEditor({ id }: { id: string }) {
  const { draft, stored, setDraft, defaults, select } = useSiteEditor();
  const index = (draft.meters ?? []).findIndex((meter) => meter.id === id);
  const meter = draft.meters?.[index];
  if (!meter) return null;
  const targets = [meter.transformer, ...unmeteredTransformers(draft, meter.transformer).filter((target) => target !== meter.transformer)];
  const metered = (["bess", "pv", "loads"] as const).find((kind) => (draft[kind] ?? []).some((asset) => asset.id === meter.transformer));
  return (
    <InspectorPanel
      itemKey={`meter:${id}`}
      title={titleOf("Feeder meter", meter)}
      description="On the HV side of an asset's transformer (the POI meter is always there)."
      badges={[slotBadge(draft, defaults?.modbus_layout, "meters", id), `on ${meter.transformer}`]}
      errorPath={["meters", index]}
      removeLabel={`Remove meter ${id}`}
      onRemove={() => {
        setDraft((current) => removeMeter(current, id));
        select(null);
      }}
    >
      <div className="grid grid-cols-2 gap-3">
        <IdField
          label={`Meter ${id}`}
          id={id}
          fixed={isStored(stored, "meters", id)}
          problem={(candidate) => idProblem(draft, "meters", candidate, id)}
          onRename={(to) => {
            setDraft((current) => renameMeter(current, id, to));
            select({ kind: "meter", id: to });
          }}
        />
        <TextField path={["meters", index, "name"]} label="Name" placeholder={id} />
        <SelectField
          path={["meters", index, "transformer"]}
          label="Meters the transformer of"
          options={targets.map((target) => ({ value: target, label: target }))}
        />
        <SlotField group="meters" index={index} id={id} />
      </div>
      {metered && (
        <Button type="button" size="sm" variant="outline" onClick={() => select({ kind: metered, id: meter.transformer })}>
          Edit {meter.transformer}
        </Button>
      )}
    </InspectorPanel>
  );
}
