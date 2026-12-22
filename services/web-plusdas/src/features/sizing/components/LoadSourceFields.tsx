import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { HistorianPointsFields } from "./HistorianPointsFields";
import type { TypicalLoadType } from "@/api/types/optimizer";
import { BROWSER_TIME_ZONE } from "@/shared/hooks/useDisplayTimeZone";
import { TYPICAL_LOAD_TYPE_LABELS, timezoneDefault, type LoadKind, type StudyDraft } from "../lib/draft";

interface Props {
  draft: StudyDraft;
  onChange: (patch: Partial<StudyDraft>) => void;
}

/** Where the load profile comes from: historian points the user picks (added or subtracted), a
 * profile typed or pasted as CSV, or a typical (estimated) profile of a load type. */
export function LoadSourceFields({ draft, onChange }: Props) {
  return (
    <div className="space-y-3">
      <ToggleGroup
        type="single"
        value={draft.loadKind}
        onValueChange={value => {
          if (!value) return;
          const kind = value as LoadKind;
          onChange({ loadKind: kind, ...(kind === "typical" ? timezoneDefault(draft, BROWSER_TIME_ZONE) : {}) });
        }}
        className="flex flex-wrap justify-start"
      >
        <ToggleGroupItem value="historian" size="sm">From the historian</ToggleGroupItem>
        <ToggleGroupItem value="manual" size="sm">Enter / paste CSV</ToggleGroupItem>
        <ToggleGroupItem value="typical" size="sm">Typical profile</ToggleGroupItem>
        <ToggleGroupItem value="none" size="sm">Not yet</ToggleGroupItem>
      </ToggleGroup>
      {draft.loadKind === "historian" && (
        <HistorianPointsFields
          idPrefix="sizing-load"
          value={{ siteId: draft.siteId, components: draft.components, startDate: draft.startDate, endDate: draft.endDate }}
          onChange={patch => onChange(patch)}
          hint={draft.pvKind === "none"
            ? "Pick the grid meter (import positive), or the site load and subtract PV. Only power points (W, kW, MW) are listed."
            : "Pick the site's consumption (load before PV). Only power points (W, kW, MW) are listed."}
        />
      )}
      {draft.loadKind === "typical" && <TypicalFields draft={draft} onChange={onChange} />}
      {draft.loadKind === "manual" && (
        <div className="space-y-1">
          <Label htmlFor="sizing-csv" className="text-xs text-muted-foreground">
            Net grid import in kW, one "time,kW" line each (ISO times; without an offset they are read as UTC)
          </Label>
          <Textarea
            id="sizing-csv"
            rows={6}
            className="font-mono text-xs"
            placeholder={"time,kw\n2026-01-01T00:00:00Z,312.5\n2026-01-01T00:15:00Z,305.1"}
            value={draft.manualCsv}
            onChange={event => onChange({ manualCsv: event.target.value })}
          />
          <Input
            type="file"
            accept=".csv,text/csv,text/plain"
            className="h-8 text-xs"
            onChange={event => {
              const file = event.target.files?.[0];
              if (file) void file.text().then(content => onChange({ manualCsv: content }));
            }}
          />
        </div>
      )}
    </div>
  );
}

/** An estimated year from a load type's typical shape, scaled to the site's min and max kW. */
function TypicalFields({ draft, onChange }: Props) {
  const number = (key: "typicalMinKw" | "typicalMaxKw" | "typicalYear", label: string, hint?: string) => (
    <div className="space-y-1">
      <Label htmlFor={`sizing-${key}`} className="text-xs text-muted-foreground">{label}</Label>
      <Input
        id={`sizing-${key}`}
        inputMode="decimal"
        className="h-8 text-sm"
        value={draft[key]}
        placeholder={hint}
        onChange={event => onChange({ [key]: event.target.value })}
      />
    </div>
  );
  return (
    <div className="space-y-2">
      <div className="grid gap-3 sm:grid-cols-4">
        <div className="space-y-1">
          <Label className="text-xs text-muted-foreground">Load type</Label>
          <Select value={draft.typicalType} onValueChange={value => onChange({ typicalType: value as TypicalLoadType })}>
            <SelectTrigger className="h-8 text-sm"><SelectValue placeholder="Pick a type" /></SelectTrigger>
            <SelectContent>
              {(Object.keys(TYPICAL_LOAD_TYPE_LABELS) as TypicalLoadType[]).map(type => (
                <SelectItem key={type} value={type}>{TYPICAL_LOAD_TYPE_LABELS[type]}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        {number("typicalMinKw", "Min kW (night / weekend base)", "e.g. 80")}
        {number("typicalMaxKw", "Max kW (yearly peak)", "e.g. 400")}
        {number("typicalYear", "Year")}
      </div>
      <p className="text-xs text-muted-foreground">
        An estimate, not metered data: hand-made weekday, weekend and seasonal shapes (northern
        hemisphere, no holidays) in the billing time zone. Good for a first look; size from real data
        before buying.
      </p>
    </div>
  );
}
