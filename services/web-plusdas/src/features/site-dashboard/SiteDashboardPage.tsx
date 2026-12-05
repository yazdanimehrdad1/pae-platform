import { useEffect, useMemo, useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft, ChevronDown, ChevronLeft, ChevronRight, LayoutDashboard, ListOrdered, Pencil, Plus, RefreshCw, Save, Settings, Trash2, X,
} from "lucide-react";
import { sitesApi } from "@/api";
import { getErrorMessage } from "@/api/client";
import type { TimeRange } from "@/api/types/historian";
import type {
  DashboardDefinition, DashboardPanel, PanelTypeSpec, RefreshSeconds, SiteDashboardRecord,
} from "@/api/types/siteDashboards";
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter,
  AlertDialogHeader, AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { cn } from "@/lib/utils";
import { EDIT_ON_LARGER_SCREEN, HideOnPhone } from "@/shared/components/HideOnPhone";
import { TimeZoneToggle } from "@/shared/components/TimeZoneToggle";
import { useDisplayTimeZone } from "@/shared/hooks/useDisplayTimeZone";
import { toast } from "@/shared/hooks/use-toast";
import { dashboardQueryKey, DashboardViewContext, type DashboardView } from "./context";
import { DashboardGrid } from "./components/DashboardGrid";
import { DashboardSettingsDialog, type DashboardSettings } from "./components/DashboardSettingsDialog";
import { PanelEditor } from "./components/PanelEditor";
import { isVersionConflict, useSiteDashboards } from "./hooks/useSiteDashboards";
import { usePanelTypes } from "./hooks/usePanelTypes";
import { useSiteCatalog } from "./hooks/useSiteCatalog";
import {
  duplicatePanel, emptyDefinition, MAX_PANELS, newPanel, PANEL_TYPE_DESCRIPTIONS, PANEL_TYPE_LABELS, problemsByPanel,
} from "./lib/layout";
import { rankChoices, rankedDashboards, rankingWith } from "./lib/ranking";
import { RANGE_LABELS, REFRESH_LABELS } from "./lib/series";


// What is being edited: the dashboard's definition and settings, as they will be saved.
interface Draft {
  dashboardId: number;
  version: number;
  name: string;
  description: string;
  definition: DashboardDefinition;
}

const draftOf = (dashboard: SiteDashboardRecord): Draft => ({
  dashboardId: dashboard.id,
  version: dashboard.version,
  name: dashboard.name,
  description: dashboard.description,
  definition: structuredClone(dashboard.definition),
});

// A site's page: its dashboards, as tabs. Each is a grid of panels anyone logged in can arrange
// (Edit), stored in backend-ot for the site. The time range and refresh start at the dashboard's
// saved ones; changing them on the page doesn't change the dashboard.
export default function SiteDashboardPage() {
  const { siteId = "" } = useParams();
  const [searchParams, setSearchParams] = useSearchParams();
  const queryClient = useQueryClient();

  const { data: site } = useQuery({ queryKey: ["site", siteId], queryFn: () => sitesApi.getById(siteId), enabled: !!siteId });
  const { display, setDisplay, timeZone, siteTimeZone } = useDisplayTimeZone(site?.timezone);
  const { dashboards: dashboardsQuery, create, update, remove, reorder, rank, reload } = useSiteDashboards(siteId);
  const dashboards = useMemo(() => dashboardsQuery.data ?? [], [dashboardsQuery.data]);

  const requestedId = Number(searchParams.get("dashboard"));
  const dashboard = dashboards.find(candidate => candidate.id === requestedId) ?? dashboards[0] ?? null;
  // Deleted devices and points are read only when the dashboard has problems, to name them.
  const { devices, formerDevices } = useSiteCatalog(siteId, { withDeleted: (dashboard?.problems?.length ?? 0) > 0 });
  const panelTypes = usePanelTypes();
  const selectDashboard = (dashboardId: number) => setSearchParams({ dashboard: String(dashboardId) }, { replace: true });

  // The viewer's time range and refresh: the dashboard's until changed here.
  const [viewRange, setViewRange] = useState<TimeRange | null>(null);
  const [viewRefresh, setViewRefresh] = useState<RefreshSeconds | null>(null);
  useEffect(() => { setViewRange(null); setViewRefresh(null); }, [dashboard?.id]);

  const [draft, setDraft] = useState<Draft | null>(null);
  const [editingPanel, setEditingPanel] = useState<DashboardPanel | null>(null);
  const [dialog, setDialog] = useState<"create" | "settings" | "delete" | null>(null);
  const editing = draft !== null && draft.dashboardId === dashboard?.id;
  const dirty = editing && dashboard !== null && (
    draft.name !== dashboard.name || draft.description !== dashboard.description
    || JSON.stringify(draft.definition) !== JSON.stringify(dashboard.definition));

  // Leaving the dashboard (another tab, another site) drops an unsaved edit.
  useEffect(() => { if (draft && draft.dashboardId !== dashboard?.id) setDraft(null); }, [dashboard?.id, draft]);

  const definition = editing ? draft.definition : dashboard?.definition ?? emptyDefinition();
  const range = viewRange ?? definition.time?.range ?? "1D";
  const refreshSeconds = viewRefresh ?? definition.time?.refresh_seconds ?? 60;
  const view: DashboardView = useMemo(() => ({
    siteId, range, timeZone, devices, formerDevices, refetchInterval: refreshSeconds > 0 ? refreshSeconds * 1000 : false,
  }), [siteId, range, timeZone, devices, formerDevices, refreshSeconds]);
  const problems = useMemo(() => problemsByPanel(dashboard?.problems), [dashboard?.problems]);

  const setPanels = (panels: DashboardPanel[]) =>
    setDraft(current => (current ? { ...current, definition: { ...current.definition, panels } } : current));

  const addPanel = (spec: PanelTypeSpec) => {
    if (!draft) return;
    const panel = newPanel(spec, draft.definition.panels);
    setPanels([...draft.definition.panels, panel]);
    setEditingPanel(panel);
  };

  const applyPanel = (panel: DashboardPanel) => {
    if (!draft) return;
    setPanels(draft.definition.panels.map(candidate => (candidate.id === panel.id ? panel : candidate)));
    setEditingPanel(null);
  };

  // Closing the editor of a panel just added (never applied with data) takes it away again.
  const closePanelEditor = () => {
    if (draft && editingPanel && "targets" in editingPanel && editingPanel.targets.length === 0) {
      const stored = draft.definition.panels.find(panel => panel.id === editingPanel.id);
      if (stored && "targets" in stored && stored.targets.length === 0) setPanels(draft.definition.panels.filter(panel => panel.id !== editingPanel.id));
    }
    setEditingPanel(null);
  };

  const save = () => {
    if (!draft) return;
    update.mutate(
      { dashboardId: draft.dashboardId, payload: { version: draft.version, name: draft.name, description: draft.description, definition: draft.definition } },
      {
        onSuccess: saved => {
          setDraft(null);
          toast({ title: "Dashboard saved", description: `"${saved.name}" is saved for everyone on this site.` });
        },
        onError: error => {
          if (isVersionConflict(error)) {
            toast({
              title: "Someone else saved this dashboard",
              description: "Your changes were not saved. Cancel to load their version, then make your change again.",
              variant: "destructive",
            });
            reload();
            return;
          }
          toast({ title: "Could not save the dashboard", description: getErrorMessage(error), variant: "destructive" });
        },
      },
    );
  };

  const createDashboard = (settings: DashboardSettings) => {
    create.mutate(
      {
        name: settings.name, description: settings.description,
        definition: { ...emptyDefinition(), time: { range: settings.range, refresh_seconds: settings.refreshSeconds } },
      },
      {
        onSuccess: created => {
          setDialog(null);
          selectDashboard(created.id);
          setDraft(draftOf(created));
        },
        onError: error => toast({ title: "Could not create the dashboard", description: getErrorMessage(error), variant: "destructive" }),
      },
    );
  };

  const applySettings = (settings: DashboardSettings) => {
    setDraft(current => current && {
      ...current, name: settings.name, description: settings.description,
      definition: { ...current.definition, time: { range: settings.range, refresh_seconds: settings.refreshSeconds } },
    });
    setViewRange(null);
    setViewRefresh(null);
    setDialog(null);
  };

  const deleteDashboard = () => {
    if (!dashboard) return;
    remove.mutate(dashboard.id, {
      onSuccess: deleted => {
        setDraft(null);
        setDialog(null);
        setSearchParams({}, { replace: true });
        toast({ title: "Dashboard deleted", description: `"${deleted.name}" is gone for everyone.` });
      },
      onError: error => toast({ title: "Could not delete the dashboard", description: getErrorMessage(error), variant: "destructive" }),
    });
  };

  const move = (offset: -1 | 1) => {
    if (!dashboard) return;
    const ids = dashboards.map(candidate => candidate.id);
    const index = ids.indexOf(dashboard.id);
    const target = index + offset;
    if (target < 0 || target >= ids.length) return;
    [ids[index], ids[target]] = [ids[target], ids[index]];
    reorder.mutate(ids, { onError: error => toast({ title: "Could not move the dashboard", description: getErrorMessage(error), variant: "destructive" }) });
  };

  // The dashboard's place on the Sites page (1 first, at most MAX_RANK); applies at once, not on Save.
  const setRank = (newRank: number | null) => {
    if (!dashboard || newRank === (dashboard.rank ?? null)) return;
    rank.mutate(rankingWith(dashboards, dashboard.id, newRank), {
      onSuccess: () => toast({
        title: newRank === null ? "Not shown on the Sites page" : `Ranked ${newRank}`,
        description: newRank === null
          ? `"${dashboard.name}" no longer shows when this site is expanded on the Sites page.`
          : `"${dashboard.name}" shows as number ${newRank} when this site is expanded on the Sites page.`,
      }),
      onError: error => toast({ title: "Could not change the ranking", description: getErrorMessage(error), variant: "destructive" }),
    });
  };
  const rankHolders = new Map(rankedDashboards(dashboards).map(ranked => [ranked.rank, ranked.name]));

  const refresh = () => queryClient.invalidateQueries({ queryKey: dashboardQueryKey(siteId) });
  const index = dashboard ? dashboards.findIndex(candidate => candidate.id === dashboard.id) : -1;

  return (
    <DashboardViewContext.Provider value={view}>
      <div className="flex min-h-full flex-col">
        <div className="space-y-3 border-b border-border p-4 md:p-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex min-w-0 items-center gap-3">
              <Button asChild variant="ghost" size="icon" aria-label="Back to sites">
                <Link to="/sites"><ArrowLeft className="h-4 w-4" /></Link>
              </Button>
              <div className="min-w-0">
                <h1 className="truncate text-2xl font-bold text-foreground md:text-3xl">{site?.name ?? "Site"}</h1>
                {site?.location && <p className="hidden text-sm text-muted-foreground sm:block">{site.location}</p>}
              </div>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {editing ? (
                <>
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="outline" className="gap-2" disabled={draft.definition.panels.length >= MAX_PANELS}>
                        <Plus className="h-4 w-4" /> Add panel <ChevronDown className="h-3.5 w-3.5" />
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end" className="w-72">
                      {panelTypes.isLoading && <DropdownMenuItem disabled>Loading panel types…</DropdownMenuItem>}
                      {panelTypes.isError && <DropdownMenuItem disabled>Could not load the panel types.</DropdownMenuItem>}
                      {panelTypes.specs.map(spec => (
                        <DropdownMenuItem key={spec.type} onSelect={() => addPanel(spec)} className="flex-col items-start gap-0.5">
                          <span className="font-medium">{PANEL_TYPE_LABELS[spec.type]}</span>
                          <span className="text-xs text-muted-foreground">{PANEL_TYPE_DESCRIPTIONS[spec.type]}</span>
                        </DropdownMenuItem>
                      ))}
                    </DropdownMenuContent>
                  </DropdownMenu>
                  <Button variant="outline" className="gap-2" onClick={() => { setDraft(null); reload(); }}>
                    <X className="h-4 w-4" /> Cancel
                  </Button>
                  <Button className="gap-2" disabled={!dirty || update.isPending} onClick={save}>
                    <Save className="h-4 w-4" /> {update.isPending ? "Saving…" : "Save"}
                  </Button>
                </>
              ) : (
                <>
                  <Select value={range} onValueChange={next => setViewRange(next as TimeRange)}>
                    <SelectTrigger className="h-9 w-full sm:w-40" aria-label="Time range"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      {Object.entries(RANGE_LABELS).map(([key, label]) => <SelectItem key={key} value={key}>{label}</SelectItem>)}
                    </SelectContent>
                  </Select>
                  <Select value={String(refreshSeconds)} onValueChange={next => setViewRefresh(Number(next) as RefreshSeconds)}>
                    <SelectTrigger className="h-9 w-full sm:w-36" aria-label="Auto refresh"><SelectValue /></SelectTrigger>
                    <SelectContent>
                      {Object.entries(REFRESH_LABELS).map(([seconds, label]) => <SelectItem key={seconds} value={seconds}>{label}</SelectItem>)}
                    </SelectContent>
                  </Select>
                  <Button variant="outline" size="icon" aria-label="Refresh now" onClick={refresh}><RefreshCw className="h-4 w-4" /></Button>
                  {dashboard && (
                    <HideOnPhone>
                      <Button variant="outline" className="gap-2" onClick={() => setDraft(draftOf(dashboard))}>
                        <Pencil className="h-4 w-4" /> Edit
                      </Button>
                    </HideOnPhone>
                  )}
                </>
              )}
            </div>
          </div>

          {editing && dashboard && (
            <div
              className="flex flex-wrap items-center gap-2 rounded-md border border-border bg-muted/40 p-2"
              role="toolbar" aria-label="Dashboard options"
            >
              <Button variant="outline" size="sm" className="gap-2" onClick={() => setDialog("settings")}>
                <Settings className="h-4 w-4" /> Name and defaults
              </Button>
              <Button variant="outline" size="sm" className="gap-1" disabled={index <= 0 || reorder.isPending} onClick={() => move(-1)}>
                <ChevronLeft className="h-4 w-4" /> Move left
              </Button>
              <Button
                variant="outline" size="sm" className="gap-1"
                disabled={index < 0 || index >= dashboards.length - 1 || reorder.isPending} onClick={() => move(1)}
              >
                Move right <ChevronRight className="h-4 w-4" />
              </Button>
              <div className="flex items-center gap-2">
                <ListOrdered className="h-4 w-4 text-muted-foreground" />
                <span className="text-sm text-muted-foreground">Rank on Sites page</span>
                <Select
                  value={dashboard.rank == null ? "none" : String(dashboard.rank)}
                  onValueChange={value => setRank(value === "none" ? null : Number(value))}
                  disabled={rank.isPending}
                >
                  <SelectTrigger className="h-9 w-full sm:w-48" aria-label="Rank on Sites page"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {rankChoices(dashboards, dashboard.id).map(choice => (
                      <SelectItem key={choice} value={String(choice)}>
                        {choice}
                        {rankHolders.get(choice) && rankHolders.get(choice) !== dashboard.name ? ` (now ${rankHolders.get(choice)})` : ""}
                      </SelectItem>
                    ))}
                    <SelectItem value="none">Not ranked</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <Button
                variant="outline" size="sm" className="gap-2 text-destructive hover:text-destructive sm:ml-auto"
                onClick={() => setDialog("delete")}
              >
                <Trash2 className="h-4 w-4" /> Delete dashboard
              </Button>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex min-w-0 flex-wrap items-center gap-1" role="tablist" aria-label="Dashboards">
              {dashboards.map(candidate => (
                <Button
                  key={candidate.id} role="tab" aria-selected={candidate.id === dashboard?.id} size="sm"
                  variant={candidate.id === dashboard?.id ? "secondary" : "ghost"}
                  className={cn("gap-1.5", candidate.id === dashboard?.id && "font-semibold")}
                  disabled={editing && candidate.id !== dashboard?.id}
                  onClick={() => selectDashboard(candidate.id)}
                >
                  <LayoutDashboard className="h-3.5 w-3.5" />
                  {editing && candidate.id === dashboard?.id ? draft.name : candidate.name}
                  {candidate.rank != null && (
                    <span
                      className="rounded-full bg-primary/15 px-1.5 text-[11px] font-semibold leading-4 text-primary"
                      title="Its rank on the Sites page"
                      aria-label={`rank ${candidate.rank} on the Sites page`}
                    >
                      {candidate.rank}
                    </span>
                  )}
                </Button>
              ))}
              {!editing && (
                <HideOnPhone>
                  <Button size="sm" variant="ghost" className="gap-1.5 text-muted-foreground" onClick={() => setDialog("create")}>
                    <Plus className="h-3.5 w-3.5" /> New dashboard
                  </Button>
                </HideOnPhone>
              )}
            </div>
            <TimeZoneToggle siteTimeZone={siteTimeZone} display={display} onDisplayChange={setDisplay} />
          </div>
          {(editing ? draft.description : dashboard?.description) && (
            <p className="text-sm text-muted-foreground">{editing ? draft.description : dashboard?.description}</p>
          )}
          {editing && <p className="text-xs text-muted-foreground">Drag panels by their title bar and resize them from the bottom-right corner. Save stores the dashboard for everyone.</p>}
        </div>

        <div className="flex-1 p-4 md:p-6">
          {dashboardsQuery.isLoading ? (
            <p className="text-sm text-muted-foreground">Loading dashboards…</p>
          ) : dashboardsQuery.isError ? (
            <p className="text-sm text-destructive">Could not load the dashboards: {getErrorMessage(dashboardsQuery.error)}</p>
          ) : !dashboard ? (
            <Card>
              <CardContent className="flex flex-col items-center gap-3 py-12 text-center">
                <LayoutDashboard className="h-8 w-8 text-muted-foreground" />
                <div>
                  <h2 className="text-lg font-semibold">No dashboards yet</h2>
                  <p className="text-sm text-muted-foreground">Build one with the charts, numbers and tables your team looks at for this site.</p>
                </div>
                <HideOnPhone note={EDIT_ON_LARGER_SCREEN}>
                  <Button className="gap-2" onClick={() => setDialog("create")}><Plus className="h-4 w-4" /> New dashboard</Button>
                </HideOnPhone>
              </CardContent>
            </Card>
          ) : definition.panels.length === 0 ? (
            <Card>
              <CardContent className="py-12 text-center text-sm text-muted-foreground">
                {editing ? "Add a panel to start." : "This dashboard has no panels yet. Edit it to add some."}
              </CardContent>
            </Card>
          ) : (
            <DashboardGrid
              panels={definition.panels}
              problemsByPanel={problems}
              editing={editing}
              onPanelsChange={setPanels}
              onEditPanel={setEditingPanel}
              onDuplicatePanel={panel => draft && draft.definition.panels.length < MAX_PANELS
                && setPanels([...draft.definition.panels, duplicatePanel(panel, draft.definition.panels)])}
              onDeletePanel={panel => draft && setPanels(draft.definition.panels.filter(candidate => candidate.id !== panel.id))}
            />
          )}
        </div>
      </div>

      <PanelEditor siteName={site?.name ?? "Site"} panel={editingPanel} onApply={applyPanel} onClose={closePanelEditor} />

      <DashboardSettingsDialog
        open={dialog === "create"}
        title="New dashboard"
        submitLabel="Create"
        initial={{ name: "", description: "", range: "1D", refreshSeconds: 60 }}
        isSaving={create.isPending}
        onSubmit={createDashboard}
        onOpenChange={open => setDialog(open ? "create" : null)}
      />
      {editing && (
        <DashboardSettingsDialog
          open={dialog === "settings"}
          title="Dashboard settings"
          submitLabel="Apply"
          initial={{
            name: draft.name, description: draft.description,
            range: draft.definition.time?.range ?? "1D", refreshSeconds: draft.definition.time?.refresh_seconds ?? 60,
          }}
          onSubmit={applySettings}
          onOpenChange={open => setDialog(open ? "settings" : null)}
        />
      )}
      <AlertDialog open={dialog === "delete"} onOpenChange={open => setDialog(open ? "delete" : null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete "{dashboard?.name}"?</AlertDialogTitle>
            <AlertDialogDescription>The dashboard and its panels are deleted for everyone on this site. The site's data stays.</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Keep it</AlertDialogCancel>
            <AlertDialogAction className="bg-destructive text-destructive-foreground hover:bg-destructive/90" onClick={deleteDashboard}>
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </DashboardViewContext.Provider>
  );
}
