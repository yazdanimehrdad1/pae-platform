import { useCallback, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { ArrowLeft, Network, PanelLeftClose, PanelLeftOpen } from "lucide-react";
import type { TimeRange } from "@/api/types/historian";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Sheet, SheetContent, SheetTitle } from "@/components/ui/sheet";
import type { RevealRequest } from "@/shared/components/DeviceAssetTree";
import { useDisplayTimeZone } from "@/shared/hooks/useDisplayTimeZone";
import { PREFERENCE_KEYS, usePreference } from "@/shared/hooks/usePreference";
import type { TimeWindow } from "./types";
import { TimeWindowControls } from "./components/TimeWindowControls";
import { TrendChart } from "./components/TrendChart";
import { ExportDataDialog } from "./components/ExportDataDialog";
import { CreateTrendDialog, DeleteTrendDialog, RenameTrendDialog } from "./components/TrendNameDialogs";
import { TrendsPanel, type TrendsPanelSection } from "./components/TrendsPanel";
import { TrendTabsBar } from "./components/TrendTabsBar";
import { useHistorianSite } from "./hooks/useHistorianSite";
import { useTrendCollection } from "./hooks/useTrendCollection";
import { useTrendsPanelLayout } from "./hooks/useTrendsPanelLayout";
import { DEFAULT_DISCRETE_MODE, isDiscreteModeId, type DiscreteModeId } from "./lib/discreteModes";
import type { ForecastAheadHours } from "./lib/timeWindows";

// The Historian: the user's saved trends as charts of one site's points over a time window. The
// Trends panel picks the current trend and edits its points; the bar above the charts manages the
// trends; the card header sets the window every chart shows.
export default function Historian() {
  const location = useLocation();
  const navigate = useNavigate();
  // The user's saved trends (intelli-gateway): edited here like local state, saved in the background.
  const trendCollection = useTrendCollection();
  const { trends, currentTrendId, setCurrentTrendId, currentTrend, clearAllPoints } = trendCollection;
  const panel = useTrendsPanelLayout();
  const { isLaptop } = panel;

  // Selection labels, filled in by the asset tree; they belong to one site, like the trends' points.
  const [pointLabels, setPointLabels] = useState<Record<string, string>>({});
  const resetSiteSelections = useCallback(() => {
    clearAllPoints();
    setPointLabels({});
  }, [clearAllPoints]);
  const { sites, selectedSiteId, setSelectedSiteId, selectedSite } = useHistorianSite(resetSiteSelections);
  const displayTimeZone = useDisplayTimeZone(selectedSite?.timezone);
  const { timeZone } = displayTimeZone;

  const [layoutCount, setLayoutCount] = useState<number>(1);
  const [timeRange, setTimeRange] = useState<TimeRange | 'custom'>('1H');
  // Off by default: the charts refresh only on Refresh, or every minute while this is on.
  const [autoRefresh, setAutoRefresh] = useState(false);
  // How far past now the PV forecast runs on a preset window (the "Forecast ahead" select).
  const [forecastAhead, setForecastAhead] = useState<ForecastAheadHours>(0);
  // A custom range is kept as UTC instants; the inputs show and take it in the display zone.
  const [customStart, setCustomStart] = useState<string>(() => new Date(Date.now() - 3_600_000).toISOString());
  const [customEnd, setCustomEnd] = useState<string>(() => new Date().toISOString());
  // The trend picked for the one-chart layout; with more charts, the first trends in order show.
  const [singleLayoutTrendId, setSingleLayoutTrendId] = useState<string | null>(null);
  const [expandedSections, setExpandedSections] = useState<Record<TrendsPanelSection, boolean>>({ collection: true, shared: true });
  const [dialog, setDialog] = useState<{ kind: "create" | "export" } | { kind: "rename" | "delete"; trendId: string } | null>(null);
  // The way status points are drawn: one of the user's preferences.
  const [discreteMode, handleDiscreteModeChange] = usePreference<DiscreteModeId>(
    PREFERENCE_KEYS.discreteMode, DEFAULT_DISCRETE_MODE, isDiscreteModeId,
  );

  const timeWindow: TimeWindow = timeRange === 'custom'
    ? { startTime: customStart, endTime: customEnd }
    : { preset: timeRange };
  const selectedPoints = currentTrend?.points || [];

  const singleLayoutTrend = trends.find(trend => trend.id === singleLayoutTrendId) ?? trends[0];
  const visibleTrends = layoutCount === 1 ? (singleLayoutTrend ? [singleLayoutTrend] : []) : trends.slice(0, layoutCount);
  const visibleTrendIds = visibleTrends.map(trend => trend.id);

  // The newest device reading across the trends on screen, as each chart reports it after a fetch.
  const [latestReadingByTrend, setLatestReadingByTrend] = useState<Record<string, number | null>>({});
  const handleLatestReading = (trendId: string, timestamp: number | null) =>
    setLatestReadingByTrend(previous => (previous[trendId] === timestamp ? previous : { ...previous, [trendId]: timestamp }));
  const latestReadings = visibleTrendIds.map(trendId => latestReadingByTrend[trendId]).filter((timestamp): timestamp is number => typeof timestamp === 'number');
  const lastDataTimeString = latestReadings.length > 0
    ? new Date(Math.max(...latestReadings)).toLocaleString('en-US', { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit', timeZone })
    : 'No data';

  const trendChartRefs = useRef<Record<string, HTMLDivElement | null>>({});
  const cardContentRef = useRef<HTMLDivElement>(null);
  const scrollToTrend = (trendId: string) => {
    const target = visibleTrendIds.includes(trendId) ? trendChartRefs.current[trendId] : null;
    if (target && cardContentRef.current) {
      const containerRect = cardContentRef.current.getBoundingClientRect();
      const targetRect = target.getBoundingClientRect();
      const scrollTop = cardContentRef.current.scrollTop;
      cardContentRef.current.scrollTo({ top: targetRect.top - containerRect.top + scrollTop - 20, behavior: 'smooth' });
    }
  };
  const selectTrend = (trendId: string) => { setCurrentTrendId(trendId); scrollToTrend(trendId); };
  const toggleCollectionTrend = (trendId: string) => {
    if (currentTrendId === trendId) setCurrentTrendId('');
    else selectTrend(trendId);
  };

  // A series name in a chart was clicked: make that chart's trend current (the tree edits the
  // current trend), open the Trends panel, and have the tree scroll to the point.
  const [revealRequest, setRevealRequest] = useState<RevealRequest | null>(null);
  const handleRevealPoint = (trendId: string, selectionId: string) => {
    setCurrentTrendId(trendId);
    panel.showPanel();
    setRevealRequest({ selectionId, requestId: Date.now() });
  };

  const trendsPanel = (
    <TrendsPanel
      trends={trends}
      currentTrendId={currentTrendId}
      onToggleTrend={toggleCollectionTrend}
      sites={sites}
      selectedSiteId={selectedSiteId}
      onSiteChange={setSelectedSiteId}
      siteName={selectedSite?.name ?? 'Site'}
      selectedPoints={selectedPoints}
      onSelectPoints={(points, labels) => {
        setPointLabels(previous => ({ ...previous, ...labels }));
        trendCollection.setCurrentTrendPoints(points);
      }}
      onResolveLabels={labels => setPointLabels(previous => ({ ...previous, ...labels }))}
      revealRequest={revealRequest}
      isWide={panel.isSidebarWide}
      onToggleWide={isLaptop ? panel.toggleSidebarWide : undefined}
      expandedSections={expandedSections}
      onToggleSection={section => setExpandedSections(previous => ({ ...previous, [section]: !previous[section] }))}
    />
  );
  const dialogTrend = dialog && "trendId" in dialog ? trends.find(trend => trend.id === dialog.trendId) ?? null : null;

  return (
    // Laptops: header fixed, charts scroll in their pane. Smaller screens: the whole page scrolls,
    // so the header moves out of the way and the charts get the screen.
    <div className="min-h-full flex flex-col xl:h-full">
      <div className="border-b border-border p-4 md:p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl md:text-3xl font-bold text-foreground">Historian</h1>
            <p className="hidden text-muted-foreground mt-1 sm:block">Time-series data analysis and trending</p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" size="sm" onClick={() => {
              if (location.state?.selectedSite) navigate('/site-devices', { state: { selectedSite: location.state.selectedSite } });
              else navigate('/sites');
            }}>
              <ArrowLeft className="w-4 h-4 mr-2" />Back to Devices
            </Button>
            <Badge variant="outline" className="bg-success/10 text-success border-success">Last: {lastDataTimeString}</Badge>
            <Button variant="outline" size="sm" disabled={!selectedSiteId} onClick={() => setDialog({ kind: "export" })}>Export Data</Button>
          </div>
        </div>
      </div>

      <div className="flex-1 flex xl:overflow-hidden">
        {isLaptop ? (
          <>
          <div className={`border-r border-border transition-all duration-300 ease-in-out flex flex-col ${!panel.isSidebarOpen ? 'w-0 opacity-0' : panel.isSidebarWide ? 'w-[30rem]' : 'w-80'}`}>
            <div className={`flex-1 overflow-hidden flex flex-col ${panel.isSidebarWide ? 'min-w-[30rem]' : 'min-w-[20rem]'}`}>
              {trendsPanel}
            </div>
          </div>

            <div className="relative border-r border-border flex flex-col justify-center">
              <Button variant="ghost" size="icon" className="h-12 w-4 rounded-none rounded-r-md border-y border-r border-border -ml-[1px] z-10 bg-background hover:bg-muted" onClick={panel.togglePanel}>
                {panel.isSidebarOpen ? <PanelLeftClose className="h-3 w-3" /> : <PanelLeftOpen className="h-3 w-3" />}
              </Button>
            </div>
          </>
        ) : (
          <Sheet open={panel.isTrendsDrawerOpen} onOpenChange={panel.setIsTrendsDrawerOpen}>
            <SheetContent side="left" aria-describedby={undefined} className="flex w-full flex-col gap-0 p-0 sm:max-w-md">
              <SheetTitle className="sr-only">Trends panel</SheetTitle>
              {trendsPanel}
            </SheetContent>
          </Sheet>
        )}

        <div className="flex-1 min-w-0 flex flex-col">
          {selectedPoints.length === 0 ? (
            <div className="flex-1 flex flex-col items-center justify-center text-muted-foreground p-6">
              <div className="w-16 h-16 bg-muted/50 rounded-full flex items-center justify-center mb-4">
                <Network className="w-8 h-8 opacity-50" />
              </div>
              <h3 className="text-lg font-semibold mb-2">No Device Selected</h3>
              <p className="max-w-sm text-center">Select a data point from the Asset tree in the Trends Panel to view historical trends.</p>
              {!isLaptop && (
                <Button variant="outline" size="sm" className="mt-4 gap-2" onClick={() => panel.setIsTrendsDrawerOpen(true)}>
                  <PanelLeftOpen className="w-4 h-4" />Open Trends Panel
                </Button>
              )}
            </div>
          ) : (
            <div className="h-full flex flex-col">
              <TrendTabsBar
                trends={trends}
                currentTrendId={currentTrendId}
                onSelectTrend={selectTrend}
                onCurrentTrendChange={setCurrentTrendId}
                onMoveTrend={trendCollection.moveTrend}
                onClearTrend={trendCollection.clearTrendPoints}
                onRenameTrend={trendId => setDialog({ kind: "rename", trendId })}
                onDeleteTrend={trendId => setDialog({ kind: "delete", trendId })}
                layoutCount={layoutCount}
                onLayoutCountChange={setLayoutCount}
                onNewTrend={() => setDialog({ kind: "create" })}
                onOpenPanel={isLaptop ? undefined : () => panel.setIsTrendsDrawerOpen(true)}
              />

              <div className="flex-1 p-2 sm:p-4 md:p-6 [@media(max-height:499px)_and_(max-width:1023px)]:p-1 xl:overflow-y-auto">
                <Card>
                  <CardHeader className="p-4 md:p-6">
                    <TimeWindowControls
                      siteId={selectedSiteId || null}
                      timeRange={timeRange}
                      onTimeRangeChange={setTimeRange}
                      customStart={customStart}
                      customEnd={customEnd}
                      onCustomStartChange={setCustomStart}
                      onCustomEndChange={setCustomEnd}
                      autoRefresh={autoRefresh}
                      onAutoRefreshChange={setAutoRefresh}
                      forecastAhead={forecastAhead}
                      onForecastAheadChange={setForecastAhead}
                      displayTimeZone={displayTimeZone}
                    />
                  </CardHeader>
                  <CardContent ref={cardContentRef} className="p-2 pt-0 sm:p-4 sm:pt-0 md:p-6 md:pt-0 [@media(max-height:499px)_and_(max-width:1023px)]:p-2 [@media(max-height:499px)_and_(max-width:1023px)]:pt-0">
                    <div className="space-y-6">
                      {visibleTrends.map((trend, index) => (
                        <div key={trend.id} ref={element => { trendChartRefs.current[trend.id] = element; }} className="border rounded-lg p-2 sm:p-4 [@media(max-height:499px)_and_(max-width:1023px)]:p-2 bg-card space-y-2">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <Label>Trend-{index + 1}: {trend.name}</Label>
                            {layoutCount === 1 && (
                              <Select value={trend.id} onValueChange={setSingleLayoutTrendId}>
                                <SelectTrigger className="w-[200px]"><SelectValue /></SelectTrigger>
                                <SelectContent>{trends.map(option => <SelectItem key={option.id} value={option.id}>{option.name}</SelectItem>)}</SelectContent>
                              </Select>
                            )}
                          </div>
                          <TrendChart selectedPoints={trend.points} timeWindow={timeWindow} timeZone={timeZone} autoRefresh={autoRefresh} forecastAheadHours={forecastAhead} scale={trendCollection.scaleOf(trend.id)} onScaleChange={scale => trendCollection.setTrendScale(trend.id, scale)} styles={trendCollection.stylesOf(trend.id)} onStylesChange={styles => trendCollection.setTrendStyles(trend.id, styles)} pointLabels={pointLabels} siteId={selectedSiteId || null} discreteMode={discreteMode} onDiscreteModeChange={handleDiscreteModeChange} onRevealPoint={selectionId => handleRevealPoint(trend.id, selectionId)} onLatestReading={timestamp => handleLatestReading(trend.id, timestamp)} />
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              </div>
            </div>
          )}
        </div>
      </div>

      <CreateTrendDialog
        open={dialog?.kind === "create"}
        onOpenChange={open => setDialog(open ? { kind: "create" } : null)}
        trendCount={trends.length}
        onCreate={trendCollection.addTrend}
      />
      <RenameTrendDialog trend={dialog?.kind === "rename" ? dialogTrend : null} onClose={() => setDialog(null)} onRename={trendCollection.renameTrend} />
      <DeleteTrendDialog trend={dialog?.kind === "delete" ? dialogTrend : null} onClose={() => setDialog(null)} onDelete={trendCollection.deleteTrend} />
      {selectedSiteId && (
        <ExportDataDialog
          open={dialog?.kind === "export"}
          onOpenChange={open => setDialog(open ? { kind: "export" } : null)}
          siteId={selectedSiteId}
          trends={trends}
          visibleTrendIds={visibleTrendIds}
          timeWindow={timeWindow}
          timeZone={timeZone}
        />
      )}
    </div>
  );
}
