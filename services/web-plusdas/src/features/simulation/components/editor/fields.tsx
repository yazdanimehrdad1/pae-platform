import type { ReactNode } from "react";
import { Trash2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { useDraftField, useSiteEditor } from "../../hooks/useSiteDraft";
import { availableSlots, pathKey, resolveSlots, slotRegisters, type DraftPath, type SlotGroup } from "../../lib/siteDraft";

// The site editor's inputs. Each one reads and writes one field of the draft by its path, and
// shows powerflow's validation messages for that path under it.

const fieldId = (path: DraftPath) => `site-${pathKey(path)}`;

function FieldMessages({ errors }: { errors: string[] }) {
  if (errors.length === 0) return null;
  return (
    <p role="alert" className="text-xs text-destructive">
      {errors.join("; ")}
    </p>
  );
}

export function NumberField({
  path,
  label,
  step,
  min,
  unit,
  optional,
}: {
  path: DraftPath;
  label: string;
  step?: number;
  min?: number;
  unit?: string;
  // Empty is allowed: the field is left out and powerflow applies its default.
  optional?: boolean;
}) {
  const { value, set, errors } = useDraftField(path);
  const id = fieldId(path);
  return (
    <div className="space-y-1">
      <Label htmlFor={id}>
        {label}
        {unit && <span className="text-muted-foreground"> ({unit})</span>}
      </Label>
      <Input
        id={id}
        type="number"
        step={step ?? "any"}
        min={min}
        value={typeof value === "number" && Number.isFinite(value) ? value : ""}
        placeholder={optional ? "default" : undefined}
        aria-invalid={errors.length > 0}
        onChange={(event) => set(event.target.value === "" ? (optional ? undefined : null) : Number(event.target.value))}
      />
      <FieldMessages errors={errors} />
    </div>
  );
}

export function TextField({ path, label, placeholder }: { path: DraftPath; label: string; placeholder?: string }) {
  const { value, set, errors } = useDraftField(path);
  const id = fieldId(path);
  return (
    <div className="space-y-1">
      <Label htmlFor={id}>{label}</Label>
      <Input
        id={id}
        value={typeof value === "string" ? value : ""}
        placeholder={placeholder}
        aria-invalid={errors.length > 0}
        onChange={(event) => set(event.target.value === "" ? null : event.target.value)}
      />
      <FieldMessages errors={errors} />
    </div>
  );
}

export function SwitchField({ path, label, fallback }: { path: DraftPath; label: string; fallback: boolean }) {
  const { value, set, errors } = useDraftField(path);
  const id = fieldId(path);
  return (
    <div className="space-y-1">
      <div className="flex items-center gap-2 pt-6">
        <Switch id={id} checked={typeof value === "boolean" ? value : fallback} onCheckedChange={set} />
        <Label htmlFor={id}>{label}</Label>
      </div>
      <FieldMessages errors={errors} />
    </div>
  );
}

export interface Option {
  value: string;
  label: string;
}

export function SelectField({
  path,
  label,
  options,
  fallback,
  onSelect,
}: {
  path: DraftPath;
  label: string;
  options: Option[];
  fallback?: string;
  // Handle a choice instead of storing it (e.g. "+ New collector").
  onSelect?: (value: string) => boolean;
}) {
  const { value, set, errors } = useDraftField(path);
  return (
    <div className="space-y-1">
      <Label>{label}</Label>
      <Select
        value={typeof value === "string" ? value : fallback}
        onValueChange={(choice) => {
          if (!onSelect?.(choice)) set(choice);
        }}
      >
        <SelectTrigger aria-label={label} aria-invalid={errors.length > 0}>
          <SelectValue placeholder="Choose" />
        </SelectTrigger>
        <SelectContent>
          {options.map((option) => (
            <SelectItem key={option.value} value={option.value}>
              {option.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <FieldMessages errors={errors} />
    </div>
  );
}

/** The Modbus slot of a BESS, PV, load or feeder meter: its register block. */
export function SlotField({ group, index, id }: { group: SlotGroup; index: number; id: string }) {
  const { draft, defaults } = useSiteEditor();
  // powerflow's layout comes with the asset defaults: until then the slot can't be shown or picked.
  const layout = defaults?.modbus_layout;
  const slot = layout ? resolveSlots(draft, group, layout).get(id) : undefined;
  const options = layout
    ? availableSlots(draft, group, layout, id).map((free) => {
        const [first, last] = slotRegisters(layout, group, free);
        return { value: String(free), label: `${free} · registers ${first}–${last}` };
      })
    : [];
  const path: DraftPath = [group, index, "modbus_slot"];
  const { set, errors } = useDraftField(path);
  return (
    <div className="space-y-1">
      <Label>Modbus slot</Label>
      <Select
        value={slot === undefined ? "" : String(slot)}
        onValueChange={(choice) => set(Number(choice))}
        disabled={!layout}
      >
        <SelectTrigger aria-label={`${id} Modbus slot`} aria-invalid={errors.length > 0}>
          <SelectValue placeholder="Choose" />
        </SelectTrigger>
        <SelectContent>
          {options.map((option) => (
            <SelectItem key={option.value} value={option.value}>
              {option.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <FieldMessages errors={errors} />
    </div>
  );
}

/** A line's impedance and rating (the POI line or a collector's feeder). */
export function LineFields({ path }: { path: DraftPath }) {
  return (
    <div className="grid grid-cols-2 gap-3">
      <NumberField path={[...path, "length_km"]} label="Length" unit="km" min={0} />
      <NumberField path={[...path, "r_ohm_per_km"]} label="R" unit="Ω/km" min={0} />
      <NumberField path={[...path, "x_ohm_per_km"]} label="X" unit="Ω/km" min={0} />
      <NumberField path={[...path, "c_nf_per_km"]} label="C" unit="nF/km" min={0} optional />
      <NumberField path={[...path, "max_i_ka"]} label="Max current" unit="kA" min={0} optional />
    </div>
  );
}

export function TransformerFields({ path }: { path: DraftPath }) {
  return (
    <div className="grid grid-cols-2 gap-3">
      <NumberField path={[...path, "s_rated_kva"]} label="Rating" unit="kVA" min={0} />
      <NumberField path={[...path, "vn_hv_kv"]} label="HV" unit="kV" min={0} />
      <NumberField path={[...path, "vn_lv_kv"]} label="LV" unit="kV" min={0} />
      <NumberField path={[...path, "z_pct"]} label="Impedance" unit="%Z" min={0} />
      <NumberField path={[...path, "x_r"]} label="X/R" min={0} optional />
      <NumberField path={[...path, "no_load_loss_kw"]} label="No-load loss" unit="kW" min={0} optional />
      <NumberField path={[...path, "i0_pct"]} label="No-load current" unit="%" min={0} optional />
    </div>
  );
}

/** An item's initial breaker position (closed unless the site says otherwise). */
export function BreakerField({ path, label = "Breaker closed at start" }: { path: DraftPath; label?: string }) {
  return <SwitchField path={[...path, "breaker", "closed"]} label={label} fallback />;
}

export function FieldGroup({ title, children }: { title: string; children: ReactNode }) {
  return (
    <fieldset className="space-y-2 border-t border-border pt-3">
      <legend className="text-sm font-medium text-muted-foreground">{title}</legend>
      {children}
    </fieldset>
  );
}

/** The editor panel's frame for one element: its title and badges, Remove (when it can be
 * removed), and powerflow's messages about the element as a whole. */
export function InspectorPanel({
  itemKey,
  title,
  description,
  badges,
  errorPath,
  removeLabel,
  removeDisabledReason,
  onRemove,
  children,
}: {
  itemKey: string;
  title: string;
  description?: string;
  badges?: string[];
  // Messages about the element as a whole (e.g. powerflow's "bess.0" errors).
  errorPath?: DraftPath;
  removeLabel?: string;
  removeDisabledReason?: string;
  onRemove?: () => void;
  children: ReactNode;
}) {
  const { errors } = useSiteEditor();
  const own = errorPath ? errors.byPath.get(pathKey(errorPath)) ?? [] : [];
  return (
    <section className="space-y-4" data-inspector={itemKey} aria-label={title}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="space-y-1">
          <h3 className="text-lg font-semibold leading-none">{title}</h3>
          {description && <p className="text-sm text-muted-foreground">{description}</p>}
          {badges && badges.length > 0 && (
            <div className="flex flex-wrap gap-1 pt-1">
              {badges.map((badge) => (
                <Badge key={badge} variant="outline">
                  {badge}
                </Badge>
              ))}
            </div>
          )}
        </div>
        {onRemove && removeLabel && (
          <Button
            type="button"
            size="sm"
            variant="ghost"
            className="gap-1 text-destructive hover:text-destructive"
            disabled={Boolean(removeDisabledReason)}
            title={removeDisabledReason}
            aria-label={removeLabel}
            onClick={onRemove}
          >
            <Trash2 className="h-4 w-4" /> Remove
          </Button>
        )}
      </div>
      {removeDisabledReason && <p className="text-xs text-muted-foreground">{removeDisabledReason}</p>}
      <FieldMessages errors={own} />
      {children}
    </section>
  );
}
