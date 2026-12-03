import { Suspense, useState, type ComponentType } from "react";
import { useQuery } from "@tanstack/react-query";
import { Card, CardContent } from "@/components/ui/card";
import type { Site } from "@/api/types/sites";
import { sitesApi } from "@/api";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Collapsible, CollapsibleContent } from "@/components/ui/collapsible";
import {
  Building2, MapPin, Settings,
  AlertTriangle, CheckCircle, ChevronRight, Clock, LayoutDashboard, List, Network
} from "lucide-react";
import { useNavigate } from "react-router-dom";
import { SiteHealthCounts } from "./components/SiteHealthCounts";
import { SITE_STATS_REFRESH_MS } from "./hooks/useSiteHealth";

/** What an expanded site card shows (the site's ranked dashboards); app/ provides it, since a
 * feature doesn't import another. */
export type SiteDetailComponent = ComponentType<{ siteId: string; siteTimeZone?: string | null }>;

interface SiteListItemProps {
  site: Site;
  onSelect: (site: Site) => void;
  SiteDetail?: SiteDetailComponent;
}

function SiteListItem({ site, onSelect, SiteDetail }: SiteListItemProps) {
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);

  const getStatusColor = (status: Site['status']) => {
    switch (status) {
      case 'online': return 'bg-success text-success-foreground hover:bg-success/90';
      case 'warning': return 'bg-warning text-warning-foreground hover:bg-warning/90';
      case 'offline': return 'bg-destructive text-destructive-foreground hover:bg-destructive/90';
    }
  };

  const getStatusIcon = (status: Site['status']) => {
    switch (status) {
      case 'online': return CheckCircle;
      case 'warning': return AlertTriangle;
      case 'offline': return Clock;
    }
  };

  const StatusIcon = getStatusIcon(site.status);

  const handleViewSLD = (e: React.MouseEvent) => {
    e.stopPropagation();
    navigate(`/sld?siteId=${encodeURIComponent(site.id)}`);
  };

  const handleOpenSite = (e: React.MouseEvent) => {
    e.stopPropagation();
    navigate(`/sites/${encodeURIComponent(site.id)}`);
  };

  const handleViewDevices = (e: React.MouseEvent) => {
    e.stopPropagation();
    onSelect(site);
  };

  // The bar toggles the health panel; it is a div (not a button) because it holds buttons.
  const handleToggleKey = (e: React.KeyboardEvent) => {
    if (e.target !== e.currentTarget) return;
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      setOpen((isOpen) => !isOpen);
    }
  };

  return (
    <Card>
      <Collapsible open={open} onOpenChange={setOpen}>
        <CardContent className="p-0">
          <div
            role="button"
            tabIndex={0}
            aria-expanded={open}
            aria-label={`${open ? "Collapse" : "Expand"} ${site.name}`}
            onClick={() => setOpen((isOpen) => !isOpen)}
            onKeyDown={handleToggleKey}
            className="flex flex-wrap items-center gap-x-6 gap-y-3 p-4 cursor-pointer rounded-lg hover:bg-muted/30 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            {/* Left: the site and its alarm counts. Right: operator, status and actions, wrapping
                under the left part (still right-aligned) when the card is too narrow for one line. */}
            <div className="flex min-w-0 flex-[1_1_27rem] flex-wrap items-center gap-x-6 gap-y-3">
              <div className="flex min-w-[12rem] flex-1 items-center space-x-4">
                <ChevronRight
                  aria-hidden
                  className={`w-4 h-4 text-muted-foreground transition-transform ${open ? "rotate-90" : ""}`}
                />
                <div className="w-10 h-10 bg-gradient-secondary rounded-lg flex items-center justify-center">
                  <Building2 className="w-5 h-5 text-white" />
                </div>
                <div className="flex-1 min-w-0">
                  <h3 className="font-semibold text-lg truncate">{site.name}</h3>
                  <p className="text-sm text-muted-foreground flex items-center min-w-0">
                    <MapPin className="w-3 h-3 mr-1" />
                    {site.location}
                  </p>
                </div>
              </div>
              <SiteHealthCounts siteId={site.id} />
            </div>

            <div className="ml-auto flex flex-wrap items-center justify-end gap-x-4 gap-y-3">
              <div className="hidden text-center w-[120px] shrink-0 sm:block">
                <div className="text-sm font-medium truncate" title={site.operator}>{site.operator}</div>
                <div className="data-label text-xs">Operator</div>
              </div>
              <div className="hidden text-center w-[180px] shrink-0 sm:block">
                <div className="text-xs truncate" title={site.lastUpdate}>{site.lastUpdate}</div>
                <div className="data-label text-xs">Updated</div>
              </div>
              <Badge className={`btn-status ${getStatusColor(site.status)} w-[90px] shrink-0 justify-center`}>
                <StatusIcon className="w-3 h-3 mr-1" />
                {site.status}
              </Badge>
              <div className="flex gap-2">
                <Button
                  size="sm"
                  onClick={handleOpenSite}
                  className="gap-2"
                >
                  <LayoutDashboard className="w-4 h-4" />
                  Dashboards
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleViewDevices}
                  className="gap-2"
                >
                  <List className="w-4 h-4" />
                  Devices
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleViewSLD}
                  className="gap-2"
                >
                  <Network className="w-4 h-4" />
                  View SLD
                </Button>
              </div>
            </div>
          </div>
          <CollapsibleContent className="border-t border-border px-4 py-3">
            {SiteDetail && (
              <Suspense fallback={<p className="text-sm text-muted-foreground" role="status">Loading…</p>}>
                <SiteDetail siteId={site.id} siteTimeZone={site.timezone} />
              </Suspense>
            )}
          </CollapsibleContent>
        </CardContent>
      </Collapsible>
    </Card>
  );
}

export default function Sites({ SiteDetail }: { SiteDetail?: SiteDetailComponent }) {
  const { data: sites = [], isLoading, isError } = useQuery<Site[]>({
    queryKey: ['sites'],
    queryFn: sitesApi.getAll,
    refetchInterval: SITE_STATS_REFRESH_MS,
  });
  const navigate = useNavigate();
  const handleSiteSelect = (site: Site) => {
    navigate(`/site-devices?siteId=${encodeURIComponent(site.id)}`, { state: { selectedSite: site } });
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="w-6 h-6 border-2 border-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (isError) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <AlertTriangle className="w-12 h-12 text-destructive mx-auto mb-4" />
          <h3 className="text-lg font-semibold mb-2">Failed to load sites</h3>
          <p className="text-muted-foreground">Check your connection and try again</p>
        </div>
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col">
      <div className="border-b border-border p-4 md:p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl md:text-3xl font-bold text-foreground">Sites</h1>
            <p className="text-muted-foreground mt-1">
              Expand a site to see its dashboards
            </p>
          </div>
          <div className="flex space-x-2">
            <Button variant="outline" size="sm" onClick={() => navigate('/sites/manage')}>
              <Settings className="w-4 h-4 mr-2" />
              Manage
            </Button>
          </div>
        </div>
      </div>

      <div className="flex-1 overflow-auto p-4 md:p-6">
        {sites.length === 0 ? (
          <div className="text-center py-12">
            <Building2 className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
            <h3 className="text-lg font-semibold mb-2">No sites yet</h3>
            <p className="text-muted-foreground">
              Add one with Manage
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {sites.map((site) => (
              <SiteListItem key={site.id} site={site} onSelect={handleSiteSelect} SiteDetail={SiteDetail} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
