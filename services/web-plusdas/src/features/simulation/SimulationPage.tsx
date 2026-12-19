import { useMemo, useState } from "react";
import { powerflowApi } from "@/api";
import { AlertTriangle, Loader2 } from "lucide-react";
import { getErrorMessage } from "@/api/client";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { AssetsPanel } from "./components/AssetsPanel";
import { MeasurementsPanel } from "./components/MeasurementsPanel";
import { ModbusPanel } from "./components/ModbusPanel";
import { ProfilesPanel } from "./components/ProfilesPanel";
import { RunControls, RunStateBadge } from "./components/RunControls";
import { ScenariosPanel } from "./components/ScenariosPanel";
import { SimulationSld } from "./components/SimulationSld";
import { SiteEditor } from "./components/editor/SiteEditor";
import { SitesPanel } from "./components/SitesPanel";
import {
  useActivateSite,
  useConditions,
  usePowerflowCommand,
  useSimStatus,
  useSite,
  useSites,
} from "./hooks/usePowerflow";
import type { SldLive } from "./lib/sldLayout";
import { EDIT_ON_LARGER_SCREEN, HideOnPhone } from "@/shared/components/HideOnPhone";

// The powerflow simulator: pick one of the stored sites, run it, send setpoints, and look at its
// profiles and Modbus layout. Site settings edits a whole stored site (assets, collectors, ratings);
// Sites duplicates one into a new site. Talks to powerflow through the same-origin /powerflow-api prefix.
const SimulationPage = () => {
  const sites = useSites();
  const status = useSimStatus();
  const [chosen, setChosen] = useState<string | null>(null);
  const selected = chosen ?? sites.data?.active ?? null;
  const site = useSite(selected ?? undefined);
  const activate = useActivateSite();
  const runState = status.data?.state;
  const active = sites.data?.active;
  const selectedIsActive = selected !== null && selected === active;
  const conditions = useConditions(selectedIsActive);
  const breakerCommand = usePowerflowCommand("Switching the breaker failed");
  const report = selectedIsActive ? conditions.data : undefined;
  const live = useMemo<SldLive | undefined>(
    () =>
      report && {
        openBreakers: new Set(report.breakers.filter((breaker) => !breaker.closed).map((breaker) => breaker.id)),
        // Tripped (active or latched faults); a warning only derates the asset.
        faulted: new Set(report.faults.filter((fault) => fault.severity === "fault").map((fault) => fault.asset_id)),
        commLost: new Set(report.comm_loss.map((item) => (item.target === "poi_meter" ? "poi_meter" : item.id ?? ""))),
      },
    [report],
  );
  const toggleBreaker = (id: string, closed: boolean) =>
    breakerCommand.mutate(() => powerflowApi.applyCondition({ type: "breaker", breaker: id, closed }));

  if (sites.isLoading) {
    return (
      <div className="p-6 flex items-center gap-2 text-muted-foreground">
        <Loader2 className="w-5 h-5 animate-spin" /> Connecting to the simulator...
      </div>
    );
  }
  if (sites.isError || !sites.data) {
    return (
      <div className="p-6">
        <Card>
          <CardContent className="p-6 text-center space-y-4">
            <AlertTriangle className="w-8 h-8 mx-auto text-destructive" />
            <p className="text-destructive">{getErrorMessage(sites.error, "The powerflow simulator is not reachable")}</p>
            <Button onClick={() => sites.refetch()}>Retry</Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="p-4 md:p-6 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold text-foreground">Simulation</h1>
          <p className="text-muted-foreground mt-1">The powerflow microgrid simulator: choose a site, run it and send setpoints</p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          {runState && <RunStateBadge state={runState} />}
          <Select value={selected ?? undefined} onValueChange={setChosen}>
            <SelectTrigger className="w-full sm:w-64" aria-label="Site">
              <SelectValue placeholder="Select site" />
            </SelectTrigger>
            <SelectContent>
              {sites.data.sites.map(({ name }) => (
                <SelectItem key={name} value={name}>
                  {name}
                  {name === active ? " (active)" : ""}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <HideOnPhone>
          <Button
            disabled={!selected || selectedIsActive || activate.isPending}
            onClick={() => selected && activate.mutate({ name: selected, state: runState })}
          >
            {runState && runState !== "stopped" ? "Stop & activate" : "Activate"}
          </Button>
          </HideOnPhone>
        </div>
      </div>

      <Tabs defaultValue="overview">
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="settings">Site settings</TabsTrigger>
          <TabsTrigger value="assets">Assets & setpoints</TabsTrigger>
          <TabsTrigger value="measurements">Measurements</TabsTrigger>
          <TabsTrigger value="profiles">Profiles</TabsTrigger>
          <TabsTrigger value="modbus">Modbus</TabsTrigger>
          <TabsTrigger value="sites">Sites</TabsTrigger>
          <TabsTrigger value="scenarios">Scenarios</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          {status.data ? (
            <HideOnPhone note={`Run controls: ${EDIT_ON_LARGER_SCREEN}`}><RunControls status={status.data} /></HideOnPhone>
          ) : status.isError ? (
            <p role="alert" className="text-destructive">{getErrorMessage(status.error)}</p>
          ) : null}
          <Card>
            <CardHeader>
              <CardTitle>{site.data?.site?.name ?? selected}</CardTitle>
              <CardDescription>
                Single line diagram of {selected}
                {selectedIsActive
                  ? " (the active site): live breaker positions and conditions; click a breaker to switch it"
                  : ", not active: Activate it to simulate it"}
                .
              </CardDescription>
            </CardHeader>
            <CardContent>
              {site.isLoading && <Loader2 className="w-6 h-6 animate-spin text-muted-foreground" />}
              {site.isError && <p role="alert" className="text-destructive">{getErrorMessage(site.error)}</p>}
              {site.data && (
                <SimulationSld config={site.data} live={live} onToggleBreaker={selectedIsActive ? toggleBreaker : undefined} />
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="settings">
          <HideOnPhone note={EDIT_ON_LARGER_SCREEN}>
          {site.data && selected && (
            <SiteEditor
              key={selected}
              siteName={selected}
              config={site.data}
              isActive={selectedIsActive}
              isDefault={sites.data.sites.some((stored) => stored.name === selected && stored.category === "default")}
              runState={runState}
            />
          )}
          </HideOnPhone>
        </TabsContent>

        <TabsContent value="assets">
          <HideOnPhone note={EDIT_ON_LARGER_SCREEN}>
          <AssetsPanel selectedIsActive={selectedIsActive} />
          </HideOnPhone>
        </TabsContent>

        <TabsContent value="measurements">
          <MeasurementsPanel selectedIsActive={selectedIsActive} />
        </TabsContent>

        <TabsContent value="profiles">
          <HideOnPhone note={EDIT_ON_LARGER_SCREEN}>
          {site.data && selected && (
            <ProfilesPanel siteName={selected} config={site.data} isActive={selectedIsActive} runState={runState} />
          )}
          </HideOnPhone>
        </TabsContent>

        <TabsContent value="modbus">
          <HideOnPhone note={EDIT_ON_LARGER_SCREEN}>
          <ModbusPanel />
          </HideOnPhone>
        </TabsContent>

        <TabsContent value="sites">
          <HideOnPhone note={EDIT_ON_LARGER_SCREEN}>
          {selected && <SitesPanel sites={sites.data} selected={selected} runState={runState} onSelect={setChosen} />}
          </HideOnPhone>
        </TabsContent>

        <TabsContent value="scenarios">
          <HideOnPhone note={EDIT_ON_LARGER_SCREEN}>
          {site.data && selected && (
            <ScenariosPanel siteName={selected} config={site.data} isActive={selectedIsActive} report={report} />
          )}
          </HideOnPhone>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default SimulationPage;
