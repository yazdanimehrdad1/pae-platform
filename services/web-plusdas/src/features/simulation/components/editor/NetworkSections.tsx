import { Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { useDraftField, useSiteEditor } from "../../hooks/useSiteDraft";
import {
  COLLECTORS_SECTION_ID,
  collectorUsers,
  idProblem,
  isStored,
  newCollector,
  removeCollector,
  renameCollector,
} from "../../lib/siteDraft";
import { EditorSection, FieldGroup, ItemCard, LineFields, NumberField, SwitchField, TextField } from "./fields";
import { IdField } from "./IdField";

// The editor's site-wide sections: the site's name and simulation settings, the grid and the POI,
// the MV collectors, and the protocol interfaces.

export function SimulationSection() {
  const startTime = useDraftField(["simulation", "start_time"]);
  const startsNow = startTime.value === "now";
  const fixedStart = typeof startTime.value === "string" && startTime.value !== "now" ? startTime.value : "2026-01-01T00:00:00Z";
  return (
    <EditorSection id="editor-simulation" title="Site and simulation" description="The site's name and how the simulation runs.">
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <TextField path={["site", "name"]} label="Display name" />
        <NumberField path={["simulation", "step_s"]} label="Step" unit="s" step={0.5} min={0.1} optional />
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
        <NumberField path={["simulation", "speed"]} label="Speed (× real time, up to 100)" step={1} min={0.1} optional />
        <NumberField path={["simulation", "start_step"]} label="Start step" step={1} min={0} optional />
        <NumberField path={["simulation", "seed"]} label="Seed" step={1} min={0} optional />
        <NumberField path={["simulation", "history_size"]} label="History size (snapshots)" step={1} min={1} optional />
        <SwitchField path={["simulation", "autostart"]} label="Autostart" fallback />
        <SwitchField path={["simulation", "test_mode"]} label="Test mode (manual stepping)" fallback={false} />
      </div>
    </EditorSection>
  );
}

export function GridPoiSection() {
  const { defaults } = useSiteEditor();
  const poiLine = useDraftField(["poi", "line"]);
  const hasLine = Boolean(poiLine.value);
  return (
    <EditorSection
      id="editor-grid"
      title="Grid and POI"
      description="The utility feeder behind its short-circuit strength, and the point of interconnection."
    >
      <FieldGroup title="Utility grid">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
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
        <div className="flex flex-wrap items-center gap-6">
          <div className="flex items-center gap-2">
            <Switch
              id="poi-line"
              checked={hasLine}
              disabled={!hasLine && !defaults}
              onCheckedChange={(on) => poiLine.set(on ? structuredClone(defaults?.line) : null)}
            />
            <Label htmlFor="poi-line">Line between the POI and the grid</Label>
          </div>
          <SwitchField path={["poi", "breaker", "closed"]} label="POI breaker closed at start" fallback />
        </div>
        {hasLine && <LineFields path={["poi", "line"]} />}
      </FieldGroup>
    </EditorSection>
  );
}

export function CollectorsSection() {
  const { draft, stored, setDraft, defaults } = useSiteEditor();
  const collectors = draft.collectors ?? [];
  return (
    <EditorSection
      id={COLLECTORS_SECTION_ID}
      title="Collectors"
      description="MV buses the BESS and PV connect to. Without a feeder line a collector is tied to the POI bus by a closed switch."
      action={
        <Button
          type="button"
          size="sm"
          variant="outline"
          className="gap-1"
          onClick={() => setDraft((current) => ({ ...current, collectors: [...(current.collectors ?? []), newCollector(current)] }))}
        >
          <Plus className="h-4 w-4" /> Add collector
        </Button>
      }
    >
      {collectors.map((collector, index) => {
        const users = collectorUsers(draft, collector.id);
        const fixed = isStored(stored, "collectors", collector.id);
        const reason =
          collectors.length === 1
            ? "A site needs at least one collector"
            : users.length > 0
              ? `Connected: ${users.join(", ")}. Move them first.`
              : undefined;
        return (
          <ItemCard
            key={collector.id}
            itemKey={`collector:${collector.id}`}
            title={collector.id}
            badges={[collector.feeder ? `feeder ${collector.feeder.length_km} km` : "switch to POI", `${users.length} connected`]}
            errorPath={["collectors", index]}
            removeLabel={`Remove collector ${collector.id}`}
            removeDisabledReason={reason}
            onRemove={() => setDraft((current) => removeCollector(current, collector.id))}
            defaultOpen={!fixed}
          >
            <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
              <IdField
                label={`Collector ${collector.id}`}
                id={collector.id}
                fixed={fixed}
                problem={(candidate) => idProblem(draft, "collectors", candidate, collector.id)}
                onRename={(to) => setDraft((current) => renameCollector(current, collector.id, to))}
              />
              <div className="flex items-center gap-2 pt-6">
                <Switch
                  id={`feeder-${collector.id}`}
                  checked={Boolean(collector.feeder)}
                  disabled={!collector.feeder && !defaults}
                  onCheckedChange={(on) =>
                    setDraft((current) => ({
                      ...current,
                      collectors: (current.collectors ?? []).map((item) =>
                        item.id === collector.id ? { ...item, feeder: on ? structuredClone(defaults?.line) : null } : item,
                      ),
                    }))
                  }
                />
                <Label htmlFor={`feeder-${collector.id}`}>Feeder line to the POI</Label>
              </div>
            </div>
            {collector.feeder && <LineFields path={["collectors", index, "feeder"]} />}
          </ItemCard>
        );
      })}
    </EditorSection>
  );
}

export function InterfacesSection() {
  return (
    <EditorSection
      id="editor-interfaces"
      title="Interfaces"
      description="The Modbus TCP server serves the PAE point standard. HTTP is always on."
    >
      <SwitchField path={["interfaces", "modbus", "enabled"]} label="Modbus TCP server" fallback={false} />
    </EditorSection>
  );
}
