import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { useDraftField, useSiteEditor } from "../../hooks/useSiteDraft";
import {
  collectorChildren,
  collectorParent,
  collectorParentOptions,
  collectorUsers,
  idProblem,
  isStored,
  POI_BUS_ID,
  removeCollector,
  renameCollector,
} from "../../lib/siteDraft";
import { FieldGroup, InspectorPanel, LineFields, NumberField, SelectField, SwitchField, TextField } from "./fields";
import { IdField } from "./IdField";

// The editor panel for the site-wide settings (name, simulation, interfaces: not on the diagram),
// the grid and POI, and one MV collector.

export function SiteSettingsEditor() {
  const startTime = useDraftField(["simulation", "start_time"]);
  const startsNow = startTime.value === "now";
  const fixedStart = typeof startTime.value === "string" && startTime.value !== "now" ? startTime.value : "2026-01-01T00:00:00Z";
  return (
    <InspectorPanel itemKey="site" title="Site settings" description="The site's name, how the simulation runs, and its interfaces.">
      <TextField path={["site", "name"]} label="Display name" />
      <FieldGroup title="Simulation">
        <div className="grid grid-cols-2 gap-3">
          <NumberField path={["simulation", "step_s"]} label="Step" unit="s" step={0.5} min={0.1} optional />
          <NumberField path={["simulation", "speed"]} label="Speed (× real time, up to 100)" step={1} min={0.1} optional />
          <NumberField path={["simulation", "start_step"]} label="Start step" step={1} min={0} optional />
          <NumberField path={["simulation", "seed"]} label="Seed" step={1} min={0} optional />
          <NumberField path={["simulation", "history_size"]} label="History size (snapshots)" step={1} min={1} optional />
        </div>
        <div className="space-y-1">
          <Label htmlFor="site-simulation.start_time">Start time (UTC, ISO 8601)</Label>
          <Input
            id="site-simulation.start_time"
            value={typeof startTime.value === "string" ? startTime.value : ""}
            disabled={startsNow}
            onChange={(event) => startTime.set(event.target.value)}
          />
          <div className="flex items-center gap-2 pt-1">
            <Switch id="start_now" checked={startsNow} onCheckedChange={(now) => startTime.set(now ? "now" : fixedStart)} />
            <Label htmlFor="start_now" className="text-xs text-muted-foreground">
              Now (the wall clock when a run starts fresh or is reset)
            </Label>
          </div>
          {startTime.errors.length > 0 && (
            <p role="alert" className="text-xs text-destructive">
              {startTime.errors.join("; ")}
            </p>
          )}
        </div>
        <SwitchField path={["simulation", "autostart"]} label="Autostart" fallback />
        <SwitchField path={["simulation", "test_mode"]} label="Test mode (manual stepping)" fallback={false} />
      </FieldGroup>
      <FieldGroup title="Interfaces">
        <p className="text-xs text-muted-foreground">The Modbus TCP server serves the PAE point standard. HTTP is always on.</p>
        <SwitchField path={["interfaces", "modbus", "enabled"]} label="Modbus TCP server" fallback={false} />
      </FieldGroup>
    </InspectorPanel>
  );
}

export function GridPoiEditor() {
  const { defaults } = useSiteEditor();
  const poiLine = useDraftField(["poi", "line"]);
  const hasLine = Boolean(poiLine.value);
  return (
    <InspectorPanel
      itemKey="grid"
      title="Grid and POI"
      description="The utility feeder behind its short-circuit strength, and the point of interconnection."
    >
      <FieldGroup title="Utility grid">
        <div className="grid grid-cols-2 gap-3">
          <NumberField path={["grid", "vn_kv"]} label="Voltage" unit="kV" min={0} optional />
          <NumberField path={["grid", "vm_pu"]} label="Source voltage" unit="pu" step={0.01} optional />
          <NumberField path={["grid", "va_degree"]} label="Source angle" unit="°" optional />
          <NumberField path={["grid", "sc_mva"]} label="Short-circuit power" unit="MVA" min={0} optional />
          <NumberField path={["grid", "x_r"]} label="X/R" min={0} optional />
        </div>
        <p className="text-xs text-muted-foreground">
          Every transformer's HV side must match the grid voltage (within 1%): change them together.
        </p>
      </FieldGroup>
      <FieldGroup title="POI">
        <div className="flex items-center gap-2">
          <Switch
            id="poi-line"
            checked={hasLine}
            disabled={!hasLine && !defaults}
            onCheckedChange={(on) => poiLine.set(on ? structuredClone(defaults?.line) : null)}
          />
          <Label htmlFor="poi-line">Line between the POI and the grid</Label>
        </div>
        {hasLine && <LineFields path={["poi", "line"]} />}
        <SwitchField path={["poi", "breaker", "closed"]} label="POI breaker closed at start" fallback />
      </FieldGroup>
    </InspectorPanel>
  );
}

export function CollectorEditor({ id }: { id: string }) {
  const { draft, stored, setDraft, defaults, select } = useSiteEditor();
  const collectors = draft.collectors ?? [];
  const index = collectors.findIndex((collector) => collector.id === id);
  const collector = collectors[index];
  if (!collector) return null;
  const users = collectorUsers(draft, id);
  const children = collectorChildren(draft, id);
  const parent = collectorParent(collector);
  const parentLabel = parent === POI_BUS_ID ? "the POI" : parent;
  const reason =
    collectors.length === 1
      ? "A site needs at least one collector."
      : users.length + children.length > 0
        ? `Connected: ${[...users, ...children].join(", ")}. Move them to another collector first.`
        : undefined;
  return (
    <InspectorPanel
      itemKey={`collector:${id}`}
      title={`Collector ${id}`}
      description="An MV bus the BESS and PV connect to. It hangs from the POI or from another collector (a chain), by its feeder line or, without one, a closed switch."
      badges={[
        collector.feeder ? `feeder ${collector.feeder.length_km} km to ${parentLabel}` : `switch to ${parentLabel}`,
        `${users.length + children.length} connected`,
      ]}
      errorPath={["collectors", index]}
      removeLabel={`Remove collector ${id}`}
      removeDisabledReason={reason}
      onRemove={() => {
        setDraft((current) => removeCollector(current, id));
        select(null);
      }}
    >
      <IdField
        label={`Collector ${id}`}
        id={id}
        fixed={isStored(stored, "collectors", id)}
        problem={(candidate) => idProblem(draft, "collectors", candidate, id)}
        onRename={(to) => {
          setDraft((current) => renameCollector(current, id, to));
          select({ kind: "collector", id: to });
        }}
      />
      <SelectField
        path={["collectors", index, "connected_to"]}
        label="Connected to"
        options={collectorParentOptions(draft, id).map((option) => ({
          value: option,
          label: option === POI_BUS_ID ? "POI bus" : `Collector ${option}`,
        }))}
        fallback={POI_BUS_ID}
      />
      <div className="flex items-center gap-2">
        <Switch
          id={`feeder-${id}`}
          checked={Boolean(collector.feeder)}
          disabled={!collector.feeder && !defaults}
          onCheckedChange={(on) =>
            setDraft((current) => ({
              ...current,
              collectors: (current.collectors ?? []).map((item) =>
                item.id === id ? { ...item, feeder: on ? structuredClone(defaults?.line) : null } : item,
              ),
            }))
          }
        />
        <Label htmlFor={`feeder-${id}`}>Feeder line to {parentLabel}</Label>
      </div>
      {collector.feeder && <LineFields path={["collectors", index, "feeder"]} />}
    </InspectorPanel>
  );
}
