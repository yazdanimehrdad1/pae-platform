import { useMemo, useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { RotateCcw, Save } from "lucide-react";
import { powerflowApi } from "@/api";
import { getErrorMessage } from "@/api/client";
import type { RunState, SiteConfig, StaleEventScenario } from "@/api/types/powerflow";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useAssetDefaults, useProfiles, useSaveSite } from "../../hooks/usePowerflow";
import { SiteEditorContext, useSiteDraft, type SiteEditorContextValue } from "../../hooks/useSiteDraft";
import { hasDraftChanges } from "../../lib/siteDraft";
import { NO_FIELD_ERRORS, siteFieldErrors, type SiteFieldErrors } from "../../lib/validationErrors";
import { toast } from "@/shared/hooks/useToast";
import { SimulationSld } from "../SimulationSld";
import { BessSection, LoadsSection, MetersSection, PvSection } from "./AssetSections";
import { CollectorsSection, GridPoiSection, InterfacesSection, SimulationSection } from "./NetworkSections";

interface Props {
  siteName: string;
  config: SiteConfig;
  isActive: boolean;
  /** A default site (2bess_1pv, ...): it can be reset to the config it shipped with. */
  isDefault: boolean;
  runState: RunState | undefined;
}

// Edits a whole stored site: simulation settings, the grid and POI, collectors, every BESS, PV,
// load and feeder meter (add, edit, remove), and the interfaces. The single line diagram shows the
// draft as it is. Save first asks powerflow to check the draft (POST /sites/{name}/check: field
// errors, and the event scenarios it would make stale, which never block the save), then replaces
// the stored site. Saving the active site while it runs stops it first. "Reset to default" (default
// sites only) loads the shipped config into the draft: saving it resets the site.
export function SiteEditor({ siteName, config, isActive, isDefault, runState }: Props) {
  const { draft, setDraft, reset, dirty } = useSiteDraft(config);
  const profiles = useProfiles();
  const defaults = useAssetDefaults(siteName);
  const [errors, setErrors] = useState<SiteFieldErrors>(NO_FIELD_ERRORS);
  const [stale, setStale] = useState<StaleEventScenario[] | null>(null);
  const check = useMutation({ mutationFn: (edited: SiteConfig) => powerflowApi.checkSite(siteName, edited) });
  const save = useSaveSite(siteName, isActive);
  const loadDefault = useMutation({ mutationFn: () => powerflowApi.getDefaultConfig(siteName) });
  const running = isActive && runState !== undefined && runState !== "stopped";
  const busy = check.isPending || save.isPending;

  const context = useMemo<SiteEditorContextValue>(
    () => ({
      draft,
      stored: config,
      setDraft,
      errors,
      loadScenarios: profiles.data?.load ?? [],
      pvScenarios: profiles.data?.pv ?? [],
      defaults: defaults.data,
    }),
    [draft, config, setDraft, errors, profiles.data, defaults.data],
  );

  const store = () =>
    save.mutate(
      { config: draft, stopFirst: running },
      {
        onSuccess: (saved) => setDraft(saved),
        onError: (error) => setErrors(siteFieldErrors(error)),
      },
    );

  const resetToDefault = () =>
    loadDefault.mutate(undefined, {
      onSuccess: (shipped) => {
        setErrors(NO_FIELD_ERRORS);
        if (!hasDraftChanges(config, shipped)) {
          reset();
          toast({
            title: `${siteName} is already as shipped`,
            description: dirty ? "Your unsaved changes were discarded." : "Nothing to reset.",
          });
          return;
        }
        setDraft(() => shipped);
        toast({
          title: `Loaded the default ${siteName}`,
          description: "Review it, then save to reset the site. Discard changes keeps the current one.",
        });
      },
      onError: (error) => toast({ title: "Couldn't load the default config", description: getErrorMessage(error), variant: "destructive" }),
    });

  const checkThenSave = () => {
    setErrors(NO_FIELD_ERRORS);
    check.mutate(draft, {
      onSuccess: (result) => {
        if (result.stale_event_scenarios.length > 0) setStale(result.stale_event_scenarios);
        else store();
      },
      onError: (error) => setErrors(siteFieldErrors(error)),
    });
  };

  return (
    <SiteEditorContext.Provider value={context}>
      <div className="space-y-4" data-site-editor={siteName}>
        <Card>
          <CardHeader>
            <CardTitle>Edit {siteName}</CardTitle>
            <CardDescription>
              Change any setting, add or remove assets and collectors. Every BESS, PV, load and meter keeps its Modbus
              slot, so removing one never moves another. Nothing changes until you save.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {errors.messages.length > 0 && (
              <div role="alert" className="rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm text-destructive">
                <p className="font-medium">powerflow didn't accept the site:</p>
                <ul className="list-disc pl-5">
                  {errors.messages.map((message) => (
                    <li key={message}>{message}</li>
                  ))}
                </ul>
              </div>
            )}
            {running && dirty && (
              <p className="text-sm text-muted-foreground">
                This is the active site and the simulation is {runState}: saving stops it, reloads the site and resets
                the run.
              </p>
            )}
            <div className="flex flex-wrap gap-2">
              <Button className="gap-2" disabled={!dirty || busy} onClick={checkThenSave}>
                <Save className="h-4 w-4" />
                {busy ? "Saving..." : running ? "Stop & save" : "Save"}
              </Button>
              <Button
                variant="outline"
                disabled={!dirty || busy}
                onClick={() => {
                  reset();
                  setErrors(NO_FIELD_ERRORS);
                }}
              >
                Discard changes
              </Button>
              {isDefault && (
                <Button variant="outline" className="gap-2" disabled={busy || loadDefault.isPending} onClick={resetToDefault}>
                  <RotateCcw className="h-4 w-4" />
                  Reset to default
                </Button>
              )}
              {dirty && <span className="self-center text-sm text-muted-foreground">Unsaved changes</span>}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Preview</CardTitle>
            <CardDescription>The single line diagram of the draft (an asset on a collector that doesn't exist isn't drawn).</CardDescription>
          </CardHeader>
          <CardContent>
            <SimulationSld config={draft} />
          </CardContent>
        </Card>

        <SimulationSection />
        <GridPoiSection />
        <CollectorsSection />
        <BessSection />
        <PvSection />
        <LoadsSection />
        <MetersSection />
        <InterfacesSection />
      </div>

      <AlertDialog open={stale !== null} onOpenChange={(open) => !open && setStale(null)}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Some event scenarios won't fit any more</AlertDialogTitle>
            <AlertDialogDescription>
              These scenarios of {siteName} name something the edited site no longer has. They stay stored and are listed
              as invalid until you fix them or the asset comes back.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <ul className="max-h-64 space-y-2 overflow-y-auto text-sm" data-stale-scenarios>
            {stale?.map((scenario) => (
              <li key={scenario.name}>
                <span className="font-medium text-foreground">{scenario.name}</span>
                {scenario.category === "default" && <span className="text-muted-foreground"> (built-in)</span>}
                <span className="block text-muted-foreground">{scenario.problems.join("; ")}</span>
              </li>
            ))}
          </ul>
          <AlertDialogFooter>
            <AlertDialogCancel>Keep editing</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => {
                setStale(null);
                store();
              }}
            >
              Save anyway
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </SiteEditorContext.Provider>
  );
}
