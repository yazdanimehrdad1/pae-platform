import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import type { TypicalPvClimate } from "@/api/types/optimizer";
import { BROWSER_TIME_ZONE } from "@/shared/hooks/useDisplayTimeZone";
import { TYPICAL_PV_CLIMATE_LABELS, timezoneDefault, type PvKind, type StudyDraft } from "../lib/draft";
import { HistorianPointsFields } from "./HistorianPointsFields";

interface Props {
  draft: StudyDraft;
  onChange: (patch: Partial<StudyDraft>) => void;
}

/** The site's PV generation (optional), on the same dates as the load: historian points, a CSV or
 * a typical (estimated) profile. With PV, the load profile is the site's consumption before PV. */
export function PvSourceFields({ draft, onChange }: Props) {
  return (
    <div className="space-y-3">
      <ToggleGroup
        type="single"
        value={draft.pvKind}
        onValueChange={value => {
          if (!value) return;
          const kind = value as PvKind;
          // The load's site and dates are the usual choice for PV.
          const defaults = kind === "historian" && !draft.pvSiteId
            ? { pvSiteId: draft.siteId, pvStartDate: draft.startDate, pvEndDate: draft.endDate }
            : kind === "typical" ? timezoneDefault(draft, BROWSER_TIME_ZONE) : {};
          onChange({ pvKind: kind, ...defaults });
        }}
        className="flex flex-wrap justify-start"
      >
        <ToggleGroupItem value="none" size="sm">No PV</ToggleGroupItem>
        <ToggleGroupItem value="historian" size="sm">From the historian</ToggleGroupItem>
        <ToggleGroupItem value="manual" size="sm">Enter / paste CSV</ToggleGroupItem>
        <ToggleGroupItem value="typical" size="sm">Typical profile</ToggleGroupItem>
      </ToggleGroup>
      {draft.pvKind === "typical" && <TypicalPvFields draft={draft} onChange={onChange} />}
      {draft.pvKind === "historian" && (
        <HistorianPointsFields
          idPrefix="sizing-pv"
          value={{ siteId: draft.pvSiteId, components: draft.pvComponents, startDate: draft.pvStartDate, endDate: draft.pvEndDate }}
          onChange={patch => onChange({
            ...(patch.siteId !== undefined ? { pvSiteId: patch.siteId } : {}),
            ...(patch.components !== undefined ? { pvComponents: patch.components } : {}),
            ...(patch.startDate !== undefined ? { pvStartDate: patch.startDate } : {}),
            ...(patch.endDate !== undefined ? { pvEndDate: patch.endDate } : {}),
          })}
          hint="Pick the PV inverter or meter points (generation positive). The dates must cover the load's."
        />
      )}
      {draft.pvKind === "manual" && (
        <div className="space-y-1">
          <Label htmlFor="sizing-pv-csv" className="text-xs text-muted-foreground">
            PV generation in kW, one "time,kW" line each, covering the load's dates
          </Label>
          <Textarea
            id="sizing-pv-csv"
            rows={5}
            className="font-mono text-xs"
            placeholder={"time,kw\n2026-06-01T12:00:00Z,180.0\n2026-06-01T12:15:00Z,182.4"}
            value={draft.pvCsv}
            onChange={event => onChange({ pvCsv: event.target.value })}
          />
          <Input
            type="file"
            accept=".csv,text/csv,text/plain"
            className="h-8 text-xs"
            onChange={event => {
              const file = event.target.files?.[0];
              if (file) void file.text().then(content => onChange({ pvCsv: content }));
            }}
          />
        </div>
      )}
    </div>
  );
}

type TypicalPvKey = "pvTypicalKwp" | "pvLatitude" | "pvLongitude" | "pvTiltDeg" | "pvAzimuthDeg";

/** Estimated PV for the load's dates from the system size, the site's location and a generic
 * weather mix. */
function TypicalPvFields({ draft, onChange }: Props) {
  const number = (key: TypicalPvKey, label: string, hint?: string) => (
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
      <div className="grid gap-3 sm:grid-cols-3">
        {number("pvTypicalKwp", "Size (kWp, DC)", "e.g. 300")}
        {number("pvLatitude", "Latitude", "e.g. 37.42")}
        {number("pvLongitude", "Longitude (west negative)", "e.g. -122.08")}
      </div>
      <div className="grid gap-3 sm:grid-cols-3">
        <div className="space-y-1">
          <Label className="text-xs text-muted-foreground">Weather</Label>
          <Select value={draft.pvClimate} onValueChange={value => onChange({ pvClimate: value as TypicalPvClimate })}>
            <SelectTrigger className="h-8 text-sm"><SelectValue /></SelectTrigger>
            <SelectContent>
              {(Object.keys(TYPICAL_PV_CLIMATE_LABELS) as TypicalPvClimate[]).map(climate => (
                <SelectItem key={climate} value={climate}>{TYPICAL_PV_CLIMATE_LABELS[climate]}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        {number("pvTiltDeg", "Tilt (degrees, optional)", "the latitude, up to 35")}
        {number("pvAzimuthDeg", "Azimuth (degrees, optional)", "facing the equator")}
      </div>
      <p className="text-xs text-muted-foreground">
        An estimate, not metered data: the sun's path at this location, clear-sky sunlight on the
        panels, 15% system losses and a generic mix of clear, partly cloudy and overcast days. No
        local weather or shading. Azimuth: 180 = south, 90 = east. The times follow the billing time
        zone above: it must be the site's.
      </p>
    </div>
  );
}
