import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { useDraftField, useSiteEditor } from "../../hooks/useSiteDraft";
import {
  nodeChildren,
  nodeParent,
  nodeParentOptions,
  nodeUsers,
  idProblem,
  isStored,
  POI_BUS_ID,
  removeNode,
  renameNode,
} from "../../lib/siteDraft";
import { FieldGroup, InspectorPanel, LineFields, NumberField, SelectField, SwitchField, TextField } from "./fields";
import { IdField } from "./IdField";

// The editor panel for the site-wide settings (name, simulation, interfaces: not on the diagram),
// the grid and POI, and one MV node.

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

export function NodeEditor({ id }: { id: string }) {
  const { draft, stored, setDraft, defaults, select } = useSiteEditor();
  const nodes = draft.nodes ?? [];
  const index = nodes.findIndex((node) => node.id === id);
  const node = nodes[index];
  if (!node) return null;
  const users = nodeUsers(draft, id);
  const children = nodeChildren(draft, id);
  const parent = nodeParent(node);
  const parentLabel = parent === POI_BUS_ID ? "the POI" : parent;
  const reason =
    nodes.length === 1
      ? "A site needs at least one node."
      : users.length + children.length > 0
        ? `Connected: ${[...users, ...children].join(", ")}. Move them to another node first.`
        : undefined;
  return (
    <InspectorPanel
      itemKey={`node:${id}`}
      title={`Node ${id}`}
      description="An MV bus the BESS and PV connect to. It hangs from the POI or from another node (a chain), by its feeder line or, without one, a closed switch."
      badges={[
        node.feeder ? `feeder ${node.feeder.length_km} km to ${parentLabel}` : `switch to ${parentLabel}`,
        `${users.length + children.length} connected`,
      ]}
      errorPath={["nodes", index]}
      removeLabel={`Remove node ${id}`}
      removeDisabledReason={reason}
      onRemove={() => {
        setDraft((current) => removeNode(current, id));
        select(null);
      }}
    >
      <IdField
        label={`Node ${id}`}
        id={id}
        fixed={isStored(stored, "nodes", id)}
        problem={(candidate) => idProblem(draft, "nodes", candidate, id)}
        onRename={(to) => {
          setDraft((current) => renameNode(current, id, to));
          select({ kind: "node", id: to });
        }}
      />
      <SelectField
        path={["nodes", index, "connected_to"]}
        label="Connected to"
        options={nodeParentOptions(draft, id).map((option) => ({
          value: option,
          label: option === POI_BUS_ID ? "POI bus" : `Node ${option}`,
        }))}
        fallback={POI_BUS_ID}
      />
      <div className="flex items-center gap-2">
        <Switch
          id={`feeder-${id}`}
          checked={Boolean(node.feeder)}
          disabled={!node.feeder && !defaults}
          onCheckedChange={(on) =>
            setDraft((current) => ({
              ...current,
              nodes: (current.nodes ?? []).map((item) =>
                item.id === id ? { ...item, feeder: on ? structuredClone(defaults?.line) : null } : item,
              ),
            }))
          }
        />
        <Label htmlFor={`feeder-${id}`}>Feeder line to {parentLabel}</Label>
      </div>
      {node.feeder && <LineFields path={["nodes", index, "feeder"]} />}
    </InspectorPanel>
  );
}
