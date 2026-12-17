import { useQuery } from "@tanstack/react-query";
import { sitesApi } from "@/api";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";

export interface SiteAccess {
  allSites: boolean;
  siteIds: number[];
}

// Which sites an account works on: every site (now and future), or only the ticked ones. The
// sites are backend-ot's (the super admin sees them all).
export function SiteAccessEditor({ value, onChange, idPrefix }: {
  value: SiteAccess;
  onChange: (next: SiteAccess) => void;
  idPrefix: string;
}) {
  const { data: sites = [], isLoading } = useQuery({ queryKey: ["sites"], queryFn: sitesApi.getAll });
  const toggle = (siteId: number, checked: boolean) => onChange({
    ...value,
    siteIds: checked ? [...value.siteIds, siteId].sort((a, b) => a - b) : value.siteIds.filter(id => id !== siteId),
  });

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between gap-3">
        <Label htmlFor={`${idPrefix}-all-sites`}>Every site</Label>
        <Switch id={`${idPrefix}-all-sites`} checked={value.allSites}
          onCheckedChange={allSites => onChange({ ...value, allSites })} />
      </div>
      {!value.allSites && (
        <div className="max-h-48 overflow-y-auto rounded-md border p-2 space-y-2">
          {isLoading && <p className="text-sm text-muted-foreground">Loading sites...</p>}
          {!isLoading && sites.length === 0 && <p className="text-sm text-muted-foreground">No sites yet.</p>}
          {sites.map(site => {
            const siteId = Number(site.id);
            const checkboxId = `${idPrefix}-site-${siteId}`;
            return (
              <div key={site.id} className="flex items-center gap-2">
                <Checkbox id={checkboxId} checked={value.siteIds.includes(siteId)}
                  onCheckedChange={checked => toggle(siteId, checked === true)} />
                <Label htmlFor={checkboxId} className="font-normal">{site.name}</Label>
              </div>
            );
          })}
        </div>
      )}
      {!value.allSites && value.siteIds.length === 0 && (
        <p className="text-xs text-muted-foreground">No sites: the account can log in but sees no site.</p>
      )}
    </div>
  );
}
