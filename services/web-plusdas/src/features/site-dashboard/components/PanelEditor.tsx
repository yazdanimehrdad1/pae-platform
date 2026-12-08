import { useEffect, useState } from "react";
import { X } from "lucide-react";
import type { AlarmSeverity } from "@/api/types/alarms";
import type { DashboardPanel, DashboardTarget, PanelReduce, PanelTypeSpec, TargetRule } from "@/api/types/siteDashboards";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { DeviceAssetTree } from "@/shared/components/DeviceAssetTree";
import { SEVERITIES_HIGH_FIRST, SEVERITY } from "@/shared/lib/alarmSeverity";
import { useDashboardView } from "../context";
import { usePanelTypes } from "../hooks/usePanelTypes";
import {
  numberLabel, PANEL_TYPE_DESCRIPTIONS, PANEL_TYPE_LABELS, panelIncomplete, panelTargets, TARGET_COLORS,
} from "../lib/layout";
import {
  describeTarget, normalizeThresholds, pointFitsRule, ruleTakesBits, ruleTakesSeries, targetSelectionId, targetsForSelection,
} from "../lib/targets";
import { seriesColor } from "@/shared/lib/chartPalette";
import { ThresholdsEditor } from "./ThresholdsEditor";

const REDUCE_OPTIONS: Record<PanelReduce, string> = { last: "Latest value", min: "Minimum", max: "Maximum", avg: "Average" };
const ALL = "all";

// How the editor names what a panel's targets may be.
const RULE_NOUNS: Record<TargetRule, string> = {
  series: "series", point: "points", measured_point: "measured points", status_point: "status points",
};

const optionalNumber = (text: string): number | null => (text.trim() === "" || !Number.isFinite(Number(text)) ? null : Number(text));

interface PanelEditorProps {
  siteName: string;
  /** The panel being edited; null closes the editor. */
  panel: DashboardPanel | null;
  onApply: (panel: DashboardPanel) => void;
  onClose: () => void;
}

// A panel's settings: its title, its data (picked in the site's asset tree), and its type's
// options. What its targets may be, how many, and the bounds of its numbers are its type's spec
// (backend-ot's panel-types catalog). Apply puts the change in the dashboard being edited; Save on
// the page stores it.
export function PanelEditor({ siteName, panel, onApply, onClose }: PanelEditorProps) {
  const [draft, setDraft] = useState<DashboardPanel | null>(panel);
  useEffect(() => setDraft(panel), [panel]);
  const { specOf } = usePanelTypes();
  const spec = draft ? specOf(draft.type) : undefined;
  const incomplete = draft ? panelIncomplete(draft, spec) : null;

  return (
    <Sheet open={panel !== null} onOpenChange={open => { if (!open) onClose(); }}>
      <SheetContent side="right" className="flex w-full flex-col gap-0 p-0 sm:max-w-2xl">
        {draft && (
          <>
            <SheetHeader className="border-b p-4 text-left">
              <SheetTitle>{PANEL_TYPE_LABELS[draft.type]} panel</SheetTitle>
              <SheetDescription>{PANEL_TYPE_DESCRIPTIONS[draft.type]}</SheetDescription>
            </SheetHeader>
            <div className="min-h-0 flex-1 space-y-5 overflow-y-auto p-4">
              <div className="space-y-1.5">
                <Label htmlFor="panel-title">Title</Label>
                <Input id="panel-title" value={draft.title ?? ""} maxLength={200}
                  onChange={event => setDraft({ ...draft, title: event.target.value })} />
              </div>
              {!spec && <p className="text-sm text-muted-foreground">Loading the panel's options…</p>}
              {spec?.targets && <TargetsSection siteName={siteName} panel={draft} targetsSpec={spec.targets} onChange={setDraft} />}
              {spec && <OptionsSection panel={draft} spec={spec} onChange={setDraft} />}
            </div>
            <SheetFooter className="flex-row justify-end gap-2 border-t p-4">
              {incomplete && <p className="mr-auto self-center text-xs text-muted-foreground">{incomplete}</p>}
              <Button variant="outline" onClick={onClose}>Cancel</Button>
              <Button disabled={!spec || incomplete !== null} onClick={() => onApply(normalizePanel(draft))}>Apply</Button>
            </SheetFooter>
          </>
        )}
      </SheetContent>
    </Sheet>
  );
}

function normalizePanel(panel: DashboardPanel): DashboardPanel {
  if ("thresholds" in panel) return { ...panel, thresholds: normalizeThresholds(panel.thresholds ?? []) };
  return panel;
}

function TargetsSection({ siteName, panel, targetsSpec, onChange }: {
  siteName: string; panel: DashboardPanel; targetsSpec: NonNullable<PanelTypeSpec["targets"]>; onChange: (panel: DashboardPanel) => void;
}) {
  const { siteId, devices, formerDevices } = useDashboardView();
  const targets = panelTargets(panel);
  const rule = targetsSpec.accepts;
  const limit = targetsSpec.max_items;
  const withColors = TARGET_COLORS[panel.type];

  const setTargets = (next: DashboardTarget[]) => {
    if (!("targets" in panel)) return;
    const allowed = ruleTakesSeries(rule) ? next : next.filter(target => target.kind === "point");
    onChange({ ...panel, targets: allowed } as DashboardPanel);
  };
  const updateTarget = (index: number, change: Partial<DashboardTarget>) =>
    setTargets(targets.map((target, position) => (position === index ? { ...target, ...change } as DashboardTarget : target)));

  return (
    <section className="space-y-3">
      <div>
        <h3 className="text-sm font-medium">Data</h3>
        <p className="text-xs text-muted-foreground">
          {limit === 1 ? `Pick one of the ${RULE_NOUNS[rule]}.` : `Pick up to ${limit} ${RULE_NOUNS[rule]}.`} Names{withColors ? " and colors" : ""} are optional.
        </p>
      </div>
      {targets.length > 0 && (
        <ul className="space-y-1.5">
          {targets.map((target, index) => {
            const info = describeTarget(target, devices, formerDevices);
            return (
              <li key={targetSelectionId(target)} className="flex items-center gap-2">
                {withColors && (
                  <input
                    type="color" className="h-8 w-8 shrink-0 cursor-pointer rounded border bg-transparent" aria-label={`Color of ${info.label}`}
                    value={target.color || seriesColor(index)} onChange={event => updateTarget(index, { color: event.target.value })}
                  />
                )}
                <Input
                  className="h-8" aria-label={`Name of ${info.label}`} placeholder={describeTarget({ ...target, label: null }, devices, formerDevices).label}
                  value={target.label ?? ""} maxLength={100}
                  onChange={event => updateTarget(index, { label: event.target.value || null })}
                />
                <Button variant="ghost" size="icon" className="h-8 w-8 shrink-0" aria-label={`Remove ${info.label}`}
                  onClick={() => setTargets(targets.filter((_, position) => position !== index))}>
                  <X className="h-4 w-4" />
                </Button>
              </li>
            );
          })}
        </ul>
      )}
      <div className="max-h-80 overflow-y-auto rounded-md border p-2">
        <DeviceAssetTree
          siteId={siteId}
          siteName={siteName}
          selectedPoints={targets.map(targetSelectionId)}
          onSelect={selectionIds => setTargets(targetsForSelection(selectionIds, targets))}
          maxPoints={limit}
          expandBitfields={ruleTakesBits(rule)}
          includeFunctions={ruleTakesSeries(rule)}
          includeForecast={ruleTakesSeries(rule)}
          pointFilter={point => pointFitsRule(rule, point)}
        />
      </div>
    </section>
  );
}

function SwitchRow({ id, label, checked, onChange }: { id: string; label: string; checked: boolean; onChange: (checked: boolean) => void }) {
  return (
    <div className="flex items-center justify-between gap-4">
      <Label htmlFor={id}>{label}</Label>
      <Switch id={id} checked={checked} onCheckedChange={onChange} />
    </div>
  );
}

// A numeric option of the panel, by its field name: its label, bounds and default come from the
// type's spec. Cleared, it takes the default (null when the option has none: automatic).
function NumberOption({ panel, spec, field, placeholder, onChange }: {
  panel: DashboardPanel; spec: PanelTypeSpec; field: string; placeholder?: string; onChange: (panel: DashboardPanel) => void;
}) {
  const number = spec.numbers?.[field];
  const value = (panel as unknown as Record<string, number | null | undefined>)[field] ?? null;
  const [text, setText] = useState(value == null ? "" : String(value));
  useEffect(() => setText(current => (optionalNumber(current) === value ? current : value == null ? "" : String(value))), [value]);
  if (!number) return null;
  const id = `panel-${field.replace(/_/g, "-")}`;
  const bounds = number.minimum != null && number.maximum != null ? `${number.minimum} to ${number.maximum}` : undefined;
  return (
    <div className="space-y-1.5">
      <Label htmlFor={id}>{numberLabel(field)}</Label>
      <Input
        id={id} type="number" className="h-9" placeholder={placeholder ?? bounds}
        min={number.minimum ?? undefined} max={number.maximum ?? undefined} step={number.integer ? 1 : "any"} value={text}
        onChange={event => {
          setText(event.target.value);
          const typed = optionalNumber(event.target.value);
          onChange({ ...panel, [field]: typed ?? number.default ?? null } as DashboardPanel);
        }}
      />
    </div>
  );
}

function UnitField({ value, onChange }: { value: string | null | undefined; onChange: (unit: string | null) => void }) {
  return (
    <div className="space-y-1.5">
      <Label htmlFor="panel-unit">Unit</Label>
      <Input id="panel-unit" className="h-9" placeholder="The point's" maxLength={20} value={value ?? ""}
        onChange={event => onChange(event.target.value || null)} />
    </div>
  );
}

function ReduceField({ value, onChange }: { value: PanelReduce; onChange: (value: PanelReduce) => void }) {
  return (
    <div className="space-y-1.5">
      <Label htmlFor="panel-reduce">Value</Label>
      <Select value={value} onValueChange={next => onChange(next as PanelReduce)}>
        <SelectTrigger id="panel-reduce" className="h-9"><SelectValue /></SelectTrigger>
        <SelectContent>
          {Object.entries(REDUCE_OPTIONS).map(([key, label]) => <SelectItem key={key} value={key}>{label}</SelectItem>)}
        </SelectContent>
      </Select>
    </div>
  );
}

// Which of the site's devices a panel covers; none ticked means all of them.
function DevicesField({ deviceIds, maxDevices, hint, onChange }: {
  deviceIds: number[]; maxDevices: number | undefined; hint: string; onChange: (deviceIds: number[]) => void;
}) {
  const { devices } = useDashboardView();
  const full = maxDevices !== undefined && deviceIds.length >= maxDevices;
  return (
    <div className="space-y-1.5">
      <Label>Devices</Label>
      <p className="text-xs text-muted-foreground">{hint}</p>
      <div className="grid max-h-48 grid-cols-1 gap-1 overflow-y-auto sm:grid-cols-2">
        {devices.map(device => {
          const checked = deviceIds.includes(device.deviceId);
          return (
            <label key={device.deviceId} className="flex items-center gap-2 text-sm">
              <Checkbox
                checked={checked} disabled={!checked && full}
                onCheckedChange={next => onChange(next ? [...deviceIds, device.deviceId] : deviceIds.filter(id => id !== device.deviceId))}
              />
              <span className="truncate">{device.deviceName}</span>
            </label>
          );
        })}
      </div>
    </div>
  );
}

function OptionsSection({ panel, spec, onChange }: { panel: DashboardPanel; spec: PanelTypeSpec; onChange: (panel: DashboardPanel) => void }) {
  const number = (field: string, placeholder?: string) => (
    <NumberOption panel={panel} spec={spec} field={field} placeholder={placeholder} onChange={onChange} />
  );
  const thresholds = (value: Parameters<typeof ThresholdsEditor>[0]["thresholds"], apply: (next: typeof value) => void) => (
    <ThresholdsEditor thresholds={value} maxThresholds={spec.max_items?.thresholds} onChange={apply} />
  );
  switch (panel.type) {
    case "timeseries":
      return (
        <section className="space-y-3">
          <h3 className="text-sm font-medium">Options</h3>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="space-y-1.5">
              <Label htmlFor="panel-style">Line</Label>
              <Select value={panel.style ?? "line"} onValueChange={style => onChange({ ...panel, style: style as "line" | "step" })}>
                <SelectTrigger id="panel-style" className="h-9"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="line">Straight</SelectItem>
                  <SelectItem value="step">Steps</SelectItem>
                </SelectContent>
              </Select>
            </div>
            {number("y_min", "Auto")}
            {number("y_max", "Auto")}
          </div>
          <SwitchRow id="panel-legend" label="Show legend" checked={panel.show_legend ?? true} onChange={show_legend => onChange({ ...panel, show_legend })} />
        </section>
      );
    case "stat":
      return (
        <section className="space-y-3">
          <h3 className="text-sm font-medium">Options</h3>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <ReduceField value={panel.reduce ?? "last"} onChange={reduce => onChange({ ...panel, reduce })} />
            {number("decimals", "Auto")}
            <UnitField value={panel.unit} onChange={unit => onChange({ ...panel, unit })} />
          </div>
          <SwitchRow id="panel-sparkline" label="Show the series under the number" checked={panel.show_sparkline ?? true}
            onChange={show_sparkline => onChange({ ...panel, show_sparkline })} />
          {thresholds(panel.thresholds ?? [], next => onChange({ ...panel, thresholds: next }))}
        </section>
      );
    case "gauge":
      return (
        <section className="space-y-3">
          <h3 className="text-sm font-medium">Options</h3>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <ReduceField value={panel.reduce ?? "last"} onChange={reduce => onChange({ ...panel, reduce })} />
            {number("min")}
            {number("max")}
            {number("decimals", "Auto")}
            <UnitField value={panel.unit} onChange={unit => onChange({ ...panel, unit })} />
          </div>
          {thresholds(panel.thresholds ?? [], next => onChange({ ...panel, thresholds: next }))}
        </section>
      );
    case "bar_gauge":
      return (
        <section className="space-y-3">
          <h3 className="text-sm font-medium">Options</h3>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <ReduceField value={panel.reduce ?? "last"} onChange={reduce => onChange({ ...panel, reduce })} />
            <div className="space-y-1.5">
              <Label htmlFor="panel-orientation">Bars</Label>
              <Select value={panel.orientation ?? "horizontal"}
                onValueChange={orientation => onChange({ ...panel, orientation: orientation as "horizontal" | "vertical" })}>
                <SelectTrigger id="panel-orientation" className="h-9"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="horizontal">Horizontal</SelectItem>
                  <SelectItem value="vertical">Vertical</SelectItem>
                </SelectContent>
              </Select>
            </div>
            {number("min")}
            {number("max")}
            {number("decimals", "Auto")}
            <UnitField value={panel.unit} onChange={unit => onChange({ ...panel, unit })} />
          </div>
          {thresholds(panel.thresholds ?? [], next => onChange({ ...panel, thresholds: next }))}
        </section>
      );
    case "heatmap":
      return (
        <section className="space-y-3">
          <h3 className="text-sm font-medium">Options</h3>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {number("color_min", "Lowest")}
            {number("color_max", "Highest")}
            {number("decimals", "Auto")}
            <UnitField value={panel.unit} onChange={unit => onChange({ ...panel, unit })} />
          </div>
        </section>
      );
    case "histogram":
      return (
        <section className="space-y-3">
          <h3 className="text-sm font-medium">Options</h3>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            {number("bins")}
            {number("min", "Lowest reading")}
            {number("max", "Highest reading")}
            {number("decimals", "Auto")}
            <UnitField value={panel.unit} onChange={unit => onChange({ ...panel, unit })} />
          </div>
        </section>
      );
    case "state_timeline":
      return (
        <section className="space-y-3">
          <h3 className="text-sm font-medium">Options</h3>
          <SwitchRow id="panel-legend" label="Show the states' legend" checked={panel.show_legend ?? true}
            onChange={show_legend => onChange({ ...panel, show_legend })} />
        </section>
      );
    case "table":
      return (
        <section className="space-y-3">
          <h3 className="text-sm font-medium">Options</h3>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">{number("max_rows")}</div>
          <SwitchRow id="panel-newest-first" label="Newest first" checked={panel.newest_first ?? true}
            onChange={newest_first => onChange({ ...panel, newest_first })} />
        </section>
      );
    case "latest_table":
      return (
        <section className="space-y-3">
          <h3 className="text-sm font-medium">Options</h3>
          <SwitchRow id="panel-device" label="Device column" checked={panel.show_device ?? true} onChange={show_device => onChange({ ...panel, show_device })} />
          <SwitchRow id="panel-time" label="Time column" checked={panel.show_time ?? true} onChange={show_time => onChange({ ...panel, show_time })} />
        </section>
      );
    case "alarms":
      return (
        <section className="space-y-3">
          <h3 className="text-sm font-medium">Options</h3>
          <div className="space-y-1.5">
            <Label htmlFor="panel-severity">Severity</Label>
            <Select value={panel.severity ?? ALL} onValueChange={severity => onChange({ ...panel, severity: severity === ALL ? null : severity as AlarmSeverity })}>
              <SelectTrigger id="panel-severity" className="h-9"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value={ALL}>All severities</SelectItem>
                {SEVERITIES_HIGH_FIRST.map(severity => <SelectItem key={severity} value={severity}>{SEVERITY[severity].label}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
          <SwitchRow id="panel-recent" label="Also list recently cleared alarms" checked={panel.show_recent ?? true}
            onChange={show_recent => onChange({ ...panel, show_recent })} />
          <DevicesField
            deviceIds={panel.device_ids ?? []} maxDevices={spec.max_items?.device_ids}
            hint="None ticked: every device and the site's own alarms." onChange={device_ids => onChange({ ...panel, device_ids })}
          />
        </section>
      );
    case "data_freshness":
      return (
        <section className="space-y-3">
          <h3 className="text-sm font-medium">Options</h3>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">{number("stale_after_seconds")}</div>
          <DevicesField
            deviceIds={panel.device_ids ?? []} maxDevices={spec.max_items?.device_ids}
            hint="None ticked: every device of the site." onChange={device_ids => onChange({ ...panel, device_ids })}
          />
        </section>
      );
    case "text":
      return (
        <section className="space-y-1.5">
          <Label htmlFor="panel-body">Text (Markdown)</Label>
          <Textarea id="panel-body" rows={12} maxLength={10000} value={panel.body ?? ""}
            placeholder={"## Notes\n- Call the operator before a manual dispatch\n- [Site manual](https://example.com)"}
            onChange={event => onChange({ ...panel, body: event.target.value })} />
        </section>
      );
  }
}
