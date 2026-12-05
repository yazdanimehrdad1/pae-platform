import { useEffect, useMemo, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, ChevronLeft, ChevronRight, LayoutDashboard } from "lucide-react";
import { getErrorMessage } from "@/api/client";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { useBreakpoint } from "@/shared/hooks/use-mobile";
import { useDisplayTimeZone } from "@/shared/hooks/useDisplayTimeZone";
import { DashboardViewContext, type DashboardView } from "./context";
import { DashboardGrid } from "./components/DashboardGrid";
import { useSiteCatalog } from "./hooks/useSiteCatalog";
import { useSiteDashboards } from "./hooks/useSiteDashboards";
import { problemsByPanel } from "./lib/layout";
import { MAX_RANK, rankedDashboards } from "./lib/ranking";
import { RANGE_LABELS } from "./lib/series";

export interface SiteRankedDashboardsProps {
  siteId: string;
  siteTimeZone?: string | null;
}

// A touch swipe steps when it moves at least this far sideways, and more sideways than up or down.
const SWIPE_MIN_PX = 60;

const dashboardsPath = (siteId: string, dashboardId?: number) =>
  `/sites/${encodeURIComponent(siteId)}${dashboardId === undefined ? "" : `?dashboard=${dashboardId}`}`;

const isTextEntry = (target: EventTarget) =>
  target instanceof HTMLElement && (target.isContentEditable || ["INPUT", "SELECT", "TEXTAREA"].includes(target.tagName));

interface StepArrowProps {
  direction: "previous" | "next";
  disabled: boolean;
  onStep: () => void;
  className?: string;
}

function StepArrow({ direction, disabled, onStep, className }: StepArrowProps) {
  const Icon = direction === "previous" ? ChevronLeft : ChevronRight;
  return (
    <Button
      variant="outline" size="icon" disabled={disabled} onClick={onStep}
      aria-label={direction === "previous" ? "Previous dashboard" : "Next dashboard"}
      className={cn(
        "rounded-full bg-background/90 shadow-md backdrop-blur transition-all",
        "hover:scale-105 hover:border-primary hover:bg-primary hover:text-primary-foreground disabled:opacity-30",
        className,
      )}
    >
      <Icon className="h-5 w-5" />
    </Button>
  );
}

interface SideArrowProps extends Omit<StepArrowProps, "className"> {
  // The dashboard it leads to; shown in a pill on hover or keyboard focus.
  targetName?: string;
}

// A large arrow on the card's side that stays at mid-screen while the dashboard scrolls past. On hover
// it grows into a pill naming where it goes, over the dashboard (the column keeps its width, so the grid
// never moves).
function SideArrow({ direction, disabled, onStep, targetName }: SideArrowProps) {
  const isPrevious = direction === "previous";
  const Icon = isPrevious ? ChevronLeft : ChevronRight;
  const peek = disabled ? undefined : targetName;
  return (
    <div className="relative z-10 h-11 w-11">
      <Button
        variant="outline" disabled={disabled} onClick={onStep} title={peek}
        aria-label={isPrevious ? "Previous dashboard" : "Next dashboard"}
        className={cn(
          "group absolute top-0 flex h-11 min-w-11 gap-0 rounded-full bg-background/90 px-3 shadow-md backdrop-blur",
          "transition-all duration-300 motion-reduce:transition-none disabled:opacity-30",
          "hover:border-primary hover:bg-primary hover:text-primary-foreground hover:shadow-lg",
          isPrevious ? "left-0 flex-row" : "right-0 flex-row-reverse",
        )}
      >
        <Icon
          className={cn(
            "h-5 w-5 shrink-0 transition-transform duration-300 motion-reduce:transition-none",
            isPrevious ? "group-hover:-translate-x-0.5" : "group-hover:translate-x-0.5",
          )}
        />
        {peek && (
          <span
            aria-hidden
            className={cn(
              "max-w-0 truncate opacity-0 transition-all duration-300 motion-reduce:transition-none",
              "group-focus-visible:max-w-[14rem] group-focus-visible:opacity-100",
              "[@media(hover:hover)]:group-hover:max-w-[14rem] [@media(hover:hover)]:group-hover:opacity-100",
              isPrevious ? "group-hover:pl-1.5 group-focus-visible:pl-1.5" : "group-hover:pr-1.5 group-focus-visible:pr-1.5",
            )}
          >
            {peek}
          </span>
        )}
      </Button>
    </div>
  );
}

// A site's ranked dashboards (up to MAX_RANK), read-only at their saved time range and refresh,
// one at a time: what the Sites page shows when a site's card is expanded. Large arrows on the sides
// stay at mid-screen while the dashboard scrolls past; ←/→ (focus in the card) and a touch swipe step
// too. Only the dashboard shown is mounted, so only it loads and refreshes data. Without any ranked
// dashboard, a pointer to the site's dashboards.
export default function SiteRankedDashboards({ siteId, siteTimeZone }: SiteRankedDashboardsProps) {
  const { dashboards: dashboardsQuery } = useSiteDashboards(siteId);
  const { timeZone } = useDisplayTimeZone(siteTimeZone);
  const isPhone = useBreakpoint() === "phone";
  const ranked = useMemo(() => rankedDashboards(dashboardsQuery.data ?? []), [dashboardsQuery.data]);

  const [shownIndex, setShownIndex] = useState(0);
  // Which way the last step went, so the next dashboard slides in from that side.
  const [stepDirection, setStepDirection] = useState<"previous" | "next" | null>(null);
  const swipeStart = useRef<{ x: number; y: number } | null>(null);
  const regionRef = useRef<HTMLDivElement>(null);
  // A ranking changed elsewhere can leave fewer dashboards than the one shown.
  useEffect(() => { if (shownIndex >= ranked.length && ranked.length > 0) setShownIndex(ranked.length - 1); }, [ranked.length, shownIndex]);
  const shown = ranked[Math.min(shownIndex, ranked.length - 1)] ?? null;
  const { devices, formerDevices } = useSiteCatalog(siteId, { withDeleted: (shown?.problems?.length ?? 0) > 0 });

  const range = shown?.definition.time?.range ?? "1D";
  const refreshSeconds = shown?.definition.time?.refresh_seconds ?? 60;
  const view: DashboardView = useMemo(() => ({
    siteId, range, timeZone, devices, formerDevices, refetchInterval: refreshSeconds > 0 ? refreshSeconds * 1000 : false,
  }), [siteId, range, timeZone, devices, formerDevices, refreshSeconds]);
  const problems = useMemo(() => problemsByPanel(shown?.problems), [shown?.problems]);

  if (dashboardsQuery.isLoading) {
    return <p className="text-sm text-muted-foreground" role="status">Loading the dashboards…</p>;
  }
  if (dashboardsQuery.isError) {
    return <p className="text-sm text-destructive">Could not load the dashboards: {getErrorMessage(dashboardsQuery.error)}</p>;
  }
  if (!shown) {
    const hasDashboards = (dashboardsQuery.data?.length ?? 0) > 0;
    return (
      <div className="flex flex-wrap items-center justify-between gap-3 py-2">
        <div className="flex items-center gap-3">
          <LayoutDashboard className="h-5 w-5 shrink-0 text-muted-foreground" aria-hidden />
          <div>
            <p className="text-sm font-medium">No ranked dashboards yet</p>
            <p className="text-sm text-muted-foreground">
              {hasDashboards
                ? `Open the site's dashboards and rank up to ${MAX_RANK} of them (Edit, then Rank on Sites page) to show them here.`
                : "Build a dashboard for this site; its first one shows here."}
            </p>
          </div>
        </div>
        <Button asChild size="sm" variant="outline" className="gap-2">
          <Link to={dashboardsPath(siteId)}>Open dashboards <ArrowRight className="h-4 w-4" /></Link>
        </Button>
      </div>
    );
  }

  const position = ranked.indexOf(shown);
  const isFirst = position <= 0;
  const isLast = position >= ranked.length - 1;
  const showAt = (index: number) => {
    if (index < 0 || index >= ranked.length || index === position) return;
    setStepDirection(index > position ? "next" : "previous");
    setShownIndex(index);
    // At an end the arrow just clicked becomes disabled and would drop focus; keep it in the card so
    // the arrow keys still work.
    const region = regionRef.current;
    if ((index === 0 || index === ranked.length - 1) && region?.contains(document.activeElement)) region.focus({ preventScroll: true });
  };
  const stepPrevious = () => showAt(position - 1);
  const stepNext = () => showAt(position + 1);

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (isTextEntry(event.target)) return;
    if (event.key === "ArrowLeft") { event.preventDefault(); stepPrevious(); }
    if (event.key === "ArrowRight") { event.preventDefault(); stepNext(); }
  };
  const onPointerDown = (event: PointerEvent<HTMLDivElement>) => {
    swipeStart.current = event.pointerType === "touch" ? { x: event.clientX, y: event.clientY } : null;
  };
  const onPointerUp = (event: PointerEvent<HTMLDivElement>) => {
    const start = swipeStart.current;
    swipeStart.current = null;
    if (!start || event.pointerType !== "touch") return;
    const sideways = event.clientX - start.x;
    if (Math.abs(sideways) < SWIPE_MIN_PX || Math.abs(sideways) <= Math.abs(event.clientY - start.y)) return;
    if (sideways < 0) stepNext(); else stepPrevious();
  };

  return (
    <div
      ref={regionRef} role="region" aria-roledescription="carousel" aria-label={`Dashboards, ${position + 1} of ${ranked.length}: ${shown.name}`}
      tabIndex={0} onKeyDown={onKeyDown} onPointerDown={onPointerDown} onPointerUp={onPointerUp}
      onPointerCancel={() => { swipeStart.current = null; }}
      className="touch-pan-y space-y-3 rounded-md outline-none focus-visible:ring-2 focus-visible:ring-ring"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2">
          {isPhone && (
            <>
              <StepArrow direction="previous" disabled={isFirst} onStep={stepPrevious} className="h-9 w-9" />
              <StepArrow direction="next" disabled={isLast} onStep={stepNext} className="h-9 w-9" />
            </>
          )}
          <h4 className="truncate text-sm font-semibold">{shown.name}</h4>
          <span className="shrink-0 text-xs text-muted-foreground">{RANGE_LABELS[range]}</span>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1" aria-label={`Dashboard ${position + 1} of ${ranked.length}`}>
            {ranked.map((dashboard, index) => (
              <button
                key={dashboard.id}
                type="button"
                aria-label={`Show ${dashboard.name}`}
                aria-current={index === position}
                title={dashboard.name}
                onClick={() => showAt(index)}
                className="group flex h-6 items-center px-1"
              >
                <span
                  className={cn(
                    "block h-2.5 rounded-full transition-all duration-300",
                    index === position ? "w-6 bg-primary" : "w-2.5 bg-muted-foreground/30 group-hover:bg-muted-foreground/60",
                  )}
                />
              </button>
            ))}
            <span className="ml-1 text-xs tabular-nums text-muted-foreground">{position + 1} / {ranked.length}</span>
          </div>
          <Button asChild size="sm" variant="ghost" className="gap-2">
            <Link to={dashboardsPath(siteId, shown.id)}>Open <ArrowRight className="h-4 w-4" /></Link>
          </Button>
        </div>
      </div>
      <div className={cn(!isPhone && "grid grid-cols-[auto_minmax(0,1fr)_auto] gap-3")}>
        {!isPhone && (
          <div className="relative z-10">
            <div className="sticky top-1/2 -translate-y-1/2">
              <SideArrow direction="previous" disabled={isFirst} onStep={stepPrevious} targetName={ranked[position - 1]?.name} />
            </div>
          </div>
        )}
        <div
          key={shown.id}
          className={cn(
            "min-w-0 animate-in fade-in duration-300 motion-reduce:animate-none",
            stepDirection === "next" && "slide-in-from-right-8",
            stepDirection === "previous" && "slide-in-from-left-8",
          )}
        >
          {shown.definition.panels.length === 0 ? (
            <p className="py-4 text-center text-sm text-muted-foreground">This dashboard has no panels yet.</p>
          ) : (
            <DashboardViewContext.Provider value={view}>
              <DashboardGrid panels={shown.definition.panels} problemsByPanel={problems} editing={false} />
            </DashboardViewContext.Provider>
          )}
        </div>
        {!isPhone && (
          <div className="relative z-10">
            <div className="sticky top-1/2 -translate-y-1/2">
              <SideArrow direction="next" disabled={isLast} onStep={stepNext} targetName={ranked[position + 1]?.name} />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
