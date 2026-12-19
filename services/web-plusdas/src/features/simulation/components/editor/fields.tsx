import { useState, type ReactNode } from "react";
import { ChevronDown, Trash2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { cn } from "@/lib/utils";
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
        value={slot === undefined ? undefined : String(slot)}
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
    <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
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
    <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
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
    <fieldset className="space-y-2">
      <legend className="text-sm font-medium text-muted-foreground">{title}</legend>
      {children}
    </fieldset>
  );
}

/** A section of the editor (Grid & POI, Collectors, BESS, ...), with its Add button. */
export function EditorSection({
  id,
  title,
  description,
  action,
  children,
}: {
  id: string;
  title: string;
  description: string;
  action?: ReactNode;
  children: ReactNode;
}) {
  return (
    <Card id={id} data-editor-section={id}>
      <CardHeader className="flex flex-row flex-wrap items-start justify-between gap-3 space-y-0">
        <div className="space-y-1.5">
          <CardTitle>{title}</CardTitle>
          <CardDescription>{description}</CardDescription>
        </div>
        {action}
      </CardHeader>
      <CardContent className="space-y-3">{children}</CardContent>
    </Card>
  );
}

/** One item of a list (a BESS, a collector, ...): a header that opens its fields, and Remove. */
export function ItemCard({
  itemKey,
  title,
  badges,
  errorPath,
  removeLabel,
  removeDisabledReason,
  onRemove,
  defaultOpen = false,
  children,
}: {
  itemKey: string;
  title: string;
  badges?: string[];
  // Messages about the item as a whole (e.g. powerflow's "bess.0" errors).
  errorPath: DraftPath;
  removeLabel: string;
  removeDisabledReason?: string;
  onRemove: () => void;
  defaultOpen?: boolean;
  children: ReactNode;
}) {
  const [open, setOpen] = useState(defaultOpen);
  const { errors } = useSiteEditor();
  const prefix = pathKey(errorPath);
  const own = errors.byPath.get(prefix) ?? [];
  const nested = [...errors.byPath.keys()].some((key) => key.startsWith(`${prefix}.`));
  return (
    <Collapsible open={open || nested} onOpenChange={setOpen} className="rounded-md border border-border" data-editor-item={itemKey}>
      <div className="flex flex-wrap items-center justify-between gap-2 p-3">
        <CollapsibleTrigger asChild>
          <button type="button" className="flex items-center gap-2 text-left font-medium text-foreground">
            <ChevronDown className={cn("h-4 w-4 transition-transform", (open || nested) && "rotate-180")} aria-hidden="true" />
            {title}
          </button>
        </CollapsibleTrigger>
        <div className="flex flex-wrap items-center gap-2">
          {badges?.map((badge) => (
            <Badge key={badge} variant="outline">
              {badge}
            </Badge>
          ))}
          {(own.length > 0 || nested) && <Badge variant="destructive">check fields</Badge>}
          <Button
            type="button"
            size="sm"
            variant="ghost"
            className="gap-1"
            disabled={Boolean(removeDisabledReason)}
            title={removeDisabledReason}
            aria-label={removeLabel}
            onClick={onRemove}
          >
            <Trash2 className="h-4 w-4" /> Remove
          </Button>
        </div>
      </div>
      <CollapsibleContent className="space-y-4 border-t border-border p-3">
        <FieldMessages errors={own} />
        {children}
      </CollapsibleContent>
    </Collapsible>
  );
}
