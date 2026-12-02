import { useEffect, useState } from "react";
import { X } from "lucide-react";
import type { AlarmSeverity } from "@/api/types/alarms";
import type { DashboardPanel, DashboardTarget, PanelReduce } from "@/api/types/siteDashboards";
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
import { maxTargets, PANEL_TYPE_DESCRIPTIONS, PANEL_TYPE_LABELS, panelIncomplete, panelTargets } from "../lib/layout";
import { describeTarget, normalizeThresholds, targetSelectionId, targetsForSelection } from "../lib/targets";
import { seriesColor } from "../panels/palette";
import { ThresholdsEditor } from "./ThresholdsEditor";

const REDUCE_OPTIONS: Record<PanelReduce, string> = { last: "Latest value", min: "Minimum", max: "Maximum", avg: "Average" };
const ALL = "all";

const optionalNumber = (text: string): number | null => (text.trim() === "" || !Number.isFinite(Number(text)) ? null : Number(text));

interface PanelEditorProps {
  siteName: string;
  /** The panel being edited; null closes the editor. */
  panel: DashboardPanel | null;
  onApply: (panel: DashboardPanel) => void;
  onClose: () => void;
}

// A panel's settings: its title, its data (picked in the site's asset tree), and its type's
// options. Apply puts the change in the dashboard being edited; Save on the page stores it.
export function PanelEditor({ siteName, panel, onApply, onClose }: PanelEditorProps) {
  const [draft, setDraft] = useState<DashboardPanel | null>(panel);
  useEffect(() => setDraft(panel), [panel]);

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
              {maxTargets(draft.type) > 0 && <TargetsSection siteName={siteName} panel={draft} onChange={setDraft} />}
              <OptionsSection panel={draft} onChange={setDraft} />
            </div>
            <SheetFooter className="flex-row justify-end gap-2 border-t p-4">
              {panelIncomplete(draft) && <p className="mr-auto self-center text-xs text-muted-foreground">{panelIncomplete(draft)}</p>}
              <Button variant="outline" onClick={onClose}>Cancel</Button>
              <Button disabled={panelIncomplete(draft) !== null} onClick={() => onApply(normalizePanel(draft))}>Apply</Button>
            </SheetFooter>
          </>
        )}
      </SheetContent>
    </Sheet>
  );
}

function normalizePanel(panel: DashboardPanel): DashboardPanel {
  if (panel.type === "stat" || panel.type === "gauge") return { ...panel, thresholds: normalizeThresholds(panel.thresholds ?? []) };
  return panel;
}

function TargetsSection({ siteName, panel, onChange }: { siteName: string; panel: DashboardPanel; onChange: (panel: DashboardPanel) => void }) {
  const { siteId, devices, formerDevices } = useDashboardView();
  const targets = panelTargets(panel);
  const pointsOnly = panel.type === "latest_table";
  const limit = maxTargets(panel.type);

  const setTargets = (next: DashboardTarget[]) => {
    if (panel.type === "latest_table") {
      onChange({ ...panel, targets: next.filter((target): target is Extract<DashboardTarget, { kind: "point" }> => target.kind === "point") });
    } else if ("targets" in panel) {
      onChange({ ...panel, targets: next } as DashboardPanel);
    }
  };
  const updateTarget = (index: number, change: Partial<DashboardTarget>) =>
    setTargets(targets.map((target, position) => (position === index ? { ...target, ...change } as DashboardTarget : target)));

  return (
    <section className="space-y-3">
      <div>
        <h3 className="text-sm font-medium">Data</h3>
        <p className="text-xs text-muted-foreground">
          {limit === 1 ? "Pick one series." : `Pick up to ${limit} ${pointsOnly ? "points" : "series"}.`} Names and colors are optional.
        </p>
      </div>
      {targets.length > 0 && (
        <ul className="space-y-1.5">
          {targets.map((target, index) => {
            const info = describeTarget(target, devices, formerDevices);
            return (
              <li key={targetSelectionId(target)} className="flex items-center gap-2">
                {!pointsOnly && (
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
          expandBitfields
          includeFunctions={!pointsOnly}
          includeForecast={!pointsOnly}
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

function NumberField({ id, label, value, placeholder, onChange }: {
  id: string; label: string; value: number | null | undefined; placeholder?: string; onChange: (value: number | null) => void;
}) {
  const [text, setText] = useState(value == null ? "" : String(value));
  useEffect(() => setText(current => (optionalNumber(current) === (value ?? null) ? current : value == null ? "" : String(value))), [value]);
  return (
    <div className="space-y-1.5">
      <Label htmlFor={id}>{label}</Label>
      <Input id={id} type="number" className="h-9" placeholder={placeholder} value={text}
        onChange={event => { setText(event.target.value); onChange(optionalNumber(event.target.value)); }} />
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

function OptionsSection({ panel, onChange }: { panel: DashboardPanel; onChange: (panel: DashboardPanel) => void }) {
  const { devices } = useDashboardView();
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
            <NumberField id="panel-y-min" label="Axis min" placeholder="Auto" value={panel.y_min} onChange={y_min => onChange({ ...panel, y_min })} />
            <NumberField id="panel-y-max" label="Axis max" placeholder="Auto" value={panel.y_max} onChange={y_max => onChange({ ...panel, y_max })} />
          </div>
          {panel.y_min != null && panel.y_max != null && panel.y_min >= panel.y_max && (
            <p className="text-xs text-destructive">Axis min must be below axis max.</p>
          )}
          <SwitchRow id="panel-legend" label="Show legend" checked={panel.show_legend ?? true} onChange={show_legend => onChange({ ...panel, show_legend })} />
        </section>
      );
    case "stat":
      return (
        <section className="space-y-3">
          <h3 className="text-sm font-medium">Options</h3>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <ReduceField value={panel.reduce ?? "last"} onChange={reduce => onChange({ ...panel, reduce })} />
            <NumberField id="panel-decimals" label="Decimals" placeholder="Auto" value={panel.decimals}
              onChange={decimals => onChange({ ...panel, decimals: decimals === null ? null : Math.min(6, Math.max(0, Math.round(decimals))) })} />
            <div className="space-y-1.5">
              <Label htmlFor="panel-unit">Unit</Label>
              <Input id="panel-unit" className="h-9" placeholder="The point's" maxLength={20} value={panel.unit ?? ""}
                onChange={event => onChange({ ...panel, unit: event.target.value || null })} />
            </div>
          </div>
          <SwitchRow id="panel-sparkline" label="Show the series under the number" checked={panel.show_sparkline ?? true}
            onChange={show_sparkline => onChange({ ...panel, show_sparkline })} />
          <ThresholdsEditor thresholds={panel.thresholds ?? []} onChange={thresholds => onChange({ ...panel, thresholds })} />
        </section>
      );
    case "gauge":
      return (
        <section className="space-y-3">
          <h3 className="text-sm font-medium">Options</h3>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <ReduceField value={panel.reduce ?? "last"} onChange={reduce => onChange({ ...panel, reduce })} />
            <NumberField id="panel-min" label="Min" value={panel.min ?? 0} onChange={min => onChange({ ...panel, min: min ?? 0 })} />
            <NumberField id="panel-max" label="Max" value={panel.max ?? 100} onChange={max => onChange({ ...panel, max: max ?? 100 })} />
            <NumberField id="panel-decimals" label="Decimals" placeholder="Auto" value={panel.decimals}
              onChange={decimals => onChange({ ...panel, decimals: decimals === null ? null : Math.min(6, Math.max(0, Math.round(decimals))) })} />
            <div className="space-y-1.5">
              <Label htmlFor="panel-unit">Unit</Label>
              <Input id="panel-unit" className="h-9" placeholder="The point's" maxLength={20} value={panel.unit ?? ""}
                onChange={event => onChange({ ...panel, unit: event.target.value || null })} />
            </div>
          </div>
          {(panel.min ?? 0) >= (panel.max ?? 100) && <p className="text-xs text-destructive">Min must be below max.</p>}
          <ThresholdsEditor thresholds={panel.thresholds ?? []} onChange={thresholds => onChange({ ...panel, thresholds })} />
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
    case "alarms": {
      const deviceIds = panel.device_ids ?? [];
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
          <div className="space-y-1.5">
            <Label>Devices</Label>
            <p className="text-xs text-muted-foreground">None ticked: every device and the site's own alarms.</p>
            <div className="grid max-h-48 grid-cols-1 gap-1 overflow-y-auto sm:grid-cols-2">
              {devices.map(device => (
                <label key={device.deviceId} className="flex items-center gap-2 text-sm">
                  <Checkbox
                    checked={deviceIds.includes(device.deviceId)}
                    onCheckedChange={checked => onChange({
                      ...panel,
                      device_ids: checked ? [...deviceIds, device.deviceId] : deviceIds.filter(id => id !== device.deviceId),
                    })}
                  />
                  <span className="truncate">{device.deviceName}</span>
                </label>
              ))}
            </div>
          </div>
        </section>
      );
    }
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
