import { useQuery } from "@tanstack/react-query";
import { Plus, Trash2 } from "lucide-react";
import { devicesApi, sitesApi } from "@/api";
import { devicePointGroups } from "@/api/devices";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { isPowerUnit } from "../lib/units";
import type { ComponentDraft, LoadKind, StudyDraft } from "../lib/draft";

interface Props {
  draft: StudyDraft;
  onChange: (patch: Partial<StudyDraft>) => void;
}

/** Where the load profile comes from: historian points the user picks (added or subtracted), or a
 * profile typed or pasted as CSV. */
export function LoadSourceFields({ draft, onChange }: Props) {
  return (
    <div className="space-y-3">
      <ToggleGroup
        type="single"
        value={draft.loadKind}
        onValueChange={value => value && onChange({ loadKind: value as LoadKind })}
        className="flex flex-wrap justify-start"
      >
        <ToggleGroupItem value="historian" size="sm">From the historian</ToggleGroupItem>
        <ToggleGroupItem value="manual" size="sm">Enter / paste CSV</ToggleGroupItem>
        <ToggleGroupItem value="none" size="sm">Not yet</ToggleGroupItem>
      </ToggleGroup>
      {draft.loadKind === "historian" && <HistorianFields draft={draft} onChange={onChange} />}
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

function HistorianFields({ draft, onChange }: Props) {
  const { data: sites = [] } = useQuery({ queryKey: ["sites"], queryFn: sitesApi.getAll });
  const { data: devices = [], isLoading } = useQuery({
    queryKey: ["sizing", "devices", draft.siteId],
    queryFn: () => devicesApi.getRecords(draft.siteId),
    enabled: draft.siteId !== "",
  });
  const powerPoints = devices.map(device => {
    const groups = devicePointGroups(device);
    const points = [...groups.standardized, ...groups.native, ...groups.virtual].filter(
      point => !point.deleted_at && isPowerUnit(point.unit),
    );
    return { device, points };
  });

  const setComponent = (index: number, patch: Partial<ComponentDraft>) =>
    onChange({ components: draft.components.map((component, at) => (at === index ? { ...component, ...patch } : component)) });

  return (
    <div className="space-y-3">
      <div className="grid gap-3 sm:grid-cols-3">
        <div className="space-y-1">
          <Label className="text-xs text-muted-foreground">Site</Label>
          <Select value={draft.siteId} onValueChange={siteId => onChange({ siteId, components: [] })}>
            <SelectTrigger className="h-8 text-sm"><SelectValue placeholder="Choose a site" /></SelectTrigger>
            <SelectContent>{sites.map(site => <SelectItem key={site.id} value={site.id}>{site.name}</SelectItem>)}</SelectContent>
          </Select>
        </div>
        <div className="space-y-1">
          <Label htmlFor="sizing-start" className="text-xs text-muted-foreground">From (UTC)</Label>
          <Input id="sizing-start" type="date" className="h-8 text-sm" value={draft.startDate} onChange={event => onChange({ startDate: event.target.value })} />
        </div>
        <div className="space-y-1">
          <Label htmlFor="sizing-end" className="text-xs text-muted-foreground">Until (UTC, not included)</Label>
          <Input id="sizing-end" type="date" className="h-8 text-sm" value={draft.endDate} onChange={event => onChange({ endDate: event.target.value })} />
        </div>
      </div>
      {draft.siteId && (
        <div className="space-y-2">
          <p className="text-xs text-muted-foreground">
            Pick the grid meter (import positive), or the site load and subtract PV. Only power points (W, kW, MW) are listed.
          </p>
          {draft.components.map((component, index) => {
            const entry = powerPoints.find(item => String(item.device.device_id) === component.deviceId);
            return (
              <div key={index} className="flex flex-wrap items-center gap-2">
                <Select value={component.sign === 1 ? "add" : "subtract"} onValueChange={value => setComponent(index, { sign: value === "add" ? 1 : -1 })}>
                  <SelectTrigger className="h-8 w-full text-sm sm:w-28"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="add">Add</SelectItem>
                    <SelectItem value="subtract">Subtract</SelectItem>
                  </SelectContent>
                </Select>
                <Select value={component.deviceId} onValueChange={deviceId => setComponent(index, { deviceId, pointId: "", label: "" })}>
                  <SelectTrigger className="h-8 w-full text-sm sm:w-48"><SelectValue placeholder={isLoading ? "Loading..." : "Device"} /></SelectTrigger>
                  <SelectContent>
                    {powerPoints.filter(item => item.points.length > 0).map(item => (
                      <SelectItem key={item.device.device_id} value={String(item.device.device_id)}>{item.device.name}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <Select
                  value={component.pointId}
                  onValueChange={pointId => {
                    const point = entry?.points.find(candidate => String(candidate.id) === pointId);
                    setComponent(index, { pointId, label: point && entry ? `${entry.device.name} / ${point.name}` : "" });
                  }}
                  disabled={!entry}
                >
                  <SelectTrigger className="h-8 w-full text-sm sm:w-56"><SelectValue placeholder="Point" /></SelectTrigger>
                  <SelectContent>
                    {(entry?.points ?? []).map(point => (
                      <SelectItem key={point.id} value={String(point.id)}>{point.name} ({point.unit})</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  aria-label="Remove this point"
                  onClick={() => onChange({ components: draft.components.filter((_, at) => at !== index) })}
                >
                  <Trash2 aria-hidden className="h-4 w-4" />
                </Button>
              </div>
            );
          })}
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="gap-1.5"
            onClick={() => onChange({ components: [...draft.components, { deviceId: "", pointId: "", label: "", sign: 1 }] })}
          >
            <Plus aria-hidden className="h-4 w-4" />Add a point
          </Button>
        </div>
      )}
    </div>
  );
}
