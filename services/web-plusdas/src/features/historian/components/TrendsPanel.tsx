import { ChevronDown, ChevronRight, Maximize2, Minimize2 } from "lucide-react";
import type { Site } from "@/api/types/sites";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { DeviceAssetTree, type RevealRequest } from "@/shared/components/DeviceAssetTree";
import type { Trend } from "../types";

export type TrendsPanelSection = "collection" | "shared";

// The Trends panel's contents: the saved trends (pick the current one), and the site's asset tree,
// which edits the current trend's points. A column beside the charts on laptops, a drawer below that.
export function TrendsPanel({
  trends, currentTrendId, onToggleTrend, sites, selectedSiteId, onSiteChange, siteName,
  selectedPoints, onSelectPoints, onResolveLabels, revealRequest, isWide, onToggleWide, expandedSections, onToggleSection,
}: {
  trends: Trend[];
  currentTrendId: string;
  onToggleTrend: (trendId: string) => void;
  sites: Site[];
  selectedSiteId: string;
  onSiteChange: (siteId: string) => void;
  siteName: string;
  selectedPoints: string[];
  onSelectPoints: (points: string[], labels: Record<string, string>) => void;
  onResolveLabels: (labels: Record<string, string>) => void;
  revealRequest: RevealRequest | null;
  /** Laptops only: the panel's width toggle (undefined hides it). */
  isWide?: boolean;
  onToggleWide?: () => void;
  /** Kept by the page, so they last while the drawer is closed. */
  expandedSections: Record<TrendsPanelSection, boolean>;
  onToggleSection: (section: TrendsPanelSection) => void;
}) {
  const isCollectionExpanded = expandedSections.collection;
  const isSharedExpanded = expandedSections.shared;
  return (
    <>
      <div className="shrink-0 border-b border-border px-4 py-3 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-foreground">Trends Panel</h2>
        {onToggleWide && <TooltipProvider>
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="ghost" size="icon" className="h-7 w-7" aria-pressed={isWide}
                aria-label={isWide ? "Narrow the trends panel" : "Widen the trends panel"}
                onClick={onToggleWide}>
                {isWide ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
              </Button>
            </TooltipTrigger>
            <TooltipContent><p>{isWide ? "Narrow panel" : "Widen panel"}</p></TooltipContent>
          </Tooltip>
        </TooltipProvider>}
      </div>
      <div className="flex-1 overflow-y-auto p-4 space-y-6">
        <section>
          <h3 className="text-sm font-medium text-foreground mb-2">Saved trends</h3>
          <div className="rounded-md border border-border bg-card overflow-hidden p-3">
            <button type="button" onClick={() => onToggleSection("collection")} className="w-full flex items-center justify-between py-1 px-2 rounded cursor-pointer hover:bg-muted/50">
              <div className="flex items-center gap-1">
                {isCollectionExpanded ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
                <span className="text-sm font-semibold">Collection</span>
              </div>
            </button>
            {isCollectionExpanded && (
              <div className="mt-1">
                {trends.length === 0 ? (
                  <p className="text-xs text-muted-foreground">No saved trends yet. Create one using the controls above.</p>
                ) : (
                  <div className="space-y-1">
                    {trends.map(trend => (
                      <div key={trend.id} role="button" tabIndex={0}
                        onClick={() => onToggleTrend(trend.id)}
                        onKeyDown={(event) => { if (event.key === 'Enter' || event.key === ' ') onToggleTrend(trend.id); }}
                        className={`w-full flex items-center gap-2 px-2 py-1 rounded text-sm text-left cursor-pointer hover:bg-muted/60 ${currentTrendId === trend.id ? "bg-muted" : ""}`}>
                        <Checkbox checked={currentTrendId === trend.id} className="mr-1 pointer-events-none" />
                        <span className={`truncate ${currentTrendId === trend.id ? "font-medium" : ""}`}>{trend.name}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </section>
        <section>
          <div className="rounded-md border border-border bg-card overflow-hidden p-3">
            <button type="button" onClick={() => onToggleSection("shared")} className="w-full flex items-center justify-between py-1 px-2 rounded cursor-pointer hover:bg-muted/50">
              <div className="flex items-center gap-1">
                {isSharedExpanded ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
                <span className="text-sm font-semibold">Shared</span>
              </div>
            </button>
            {isSharedExpanded && <div className="mt-1"><p className="text-xs text-muted-foreground">No shared trends yet.</p></div>}
          </div>
        </section>
        <section className="space-y-2">
          <h3 className="text-sm font-medium text-foreground mb-2">Asset tree</h3>
          <div className="space-y-1">
            <Label htmlFor="historian-site" className="text-xs text-muted-foreground">Site</Label>
            <Select value={selectedSiteId} onValueChange={onSiteChange}>
              <SelectTrigger id="historian-site" className="h-8 text-sm"><SelectValue placeholder="Select a site" /></SelectTrigger>
              <SelectContent>
                {sites.map(site => <SelectItem key={site.id} value={site.id}>{site.name}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
          <DeviceAssetTree
            siteId={selectedSiteId || null}
            siteName={siteName}
            selectedPoints={selectedPoints}
            onSelect={onSelectPoints}
            onResolveLabels={onResolveLabels}
            pointIdsToResolve={trends.flatMap(trend => trend.points)}
            expandBitfields
            includeFunctions
            includeForecast
            revealRequest={revealRequest}
          />
        </section>
      </div>
    </>
  );
}
