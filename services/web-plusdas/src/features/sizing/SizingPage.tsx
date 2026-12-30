import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ChevronLeft, Loader2, Play, Plus, Save, Sigma, Trash2 } from "lucide-react";
import { getErrorMessage } from "@/api/client";
import type { SizingStudy } from "@/api/types/optimizer";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { toast } from "@/shared/hooks/useToast";
import { cn } from "@/lib/utils";
import { SizingResults } from "./components/SizingResults";
import { StudyChecklist } from "./components/StudyChecklist";
import { StudyForm } from "./components/StudyForm";
import { useSizingChecklist, useSizingMutations, useSizingStudies, useSizingStudy } from "./hooks/useSizing";
import { emptyDraft, toDraft, toInputs, type StudyDraft } from "./lib/draft";

/** BESS sizing (the optimizer): studies on the left, the chosen one's inputs, checklist and
 * result on the right. The study is in the URL (?study=). */
export default function SizingPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const studyParam = Number(searchParams.get("study"));
  const studyId = Number.isInteger(studyParam) && studyParam > 0 ? studyParam : null;
  const studies = useSizingStudies();
  const { create } = useSizingMutations();

  const onNew = () =>
    create.mutate(
      { name: emptyDraft().name, inputs: toInputs(emptyDraft()).inputs },
      {
        onSuccess: study => setSearchParams({ study: String(study.id) }),
        onError: error => toast({ title: "Could not create the study", description: getErrorMessage(error), variant: "destructive" }),
      },
    );

  return (
    <div className="space-y-6 p-4 md:p-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div className="space-y-1">
          <Link to="/optimizer" className="inline-flex items-center text-xs text-muted-foreground hover:text-foreground">
            <ChevronLeft aria-hidden className="h-3.5 w-3.5" />Optimizer
          </Link>
          <h1 className="text-2xl font-semibold">BESS Sizing</h1>
          <p className="text-sm text-muted-foreground">
            Size a battery for peak shaving from a site's load profile, its tariff and the battery's cost.
          </p>
        </div>
        <Button size="sm" className="gap-1.5" onClick={onNew} disabled={create.isPending}>
          <Plus aria-hidden className="h-4 w-4" />New study
        </Button>
      </header>

      <div className="grid gap-6 xl:grid-cols-[16rem_1fr]">
        <nav aria-label="Sizing studies" className="space-y-1">
          {studies.isLoading && <p className="text-sm text-muted-foreground">Loading studies...</p>}
          {studies.isError && <p className="text-sm text-destructive">{getErrorMessage(studies.error)}</p>}
          {studies.data?.length === 0 && <p className="text-sm text-muted-foreground">No studies yet. Start one with New study.</p>}
          {studies.data?.map(study => (
            <button
              key={study.id}
              type="button"
              onClick={() => setSearchParams({ study: String(study.id) })}
              className={cn(
                "w-full rounded-md border px-3 py-2 text-left text-sm hover:bg-muted",
                study.id === studyId && "border-primary bg-muted",
              )}
            >
              <span className="block truncate font-medium">{study.name}</span>
              <span className="block text-xs text-muted-foreground">
                {study.ran_at ? `Run ${new Date(study.ran_at).toLocaleString()}` : "Not run yet"}
              </span>
            </button>
          ))}
        </nav>
        {studyId === null ? (
          <p className="text-sm text-muted-foreground">Pick a study, or start a new one.</p>
        ) : (
          <StudyWorkspace key={studyId} studyId={studyId} onDeleted={() => setSearchParams({})} />
        )}
      </div>
    </div>
  );
}

function StudyWorkspace({ studyId, onDeleted }: { studyId: number; onDeleted: () => void }) {
  const study = useSizingStudy(studyId);
  if (study.isLoading) return <p className="text-sm text-muted-foreground">Loading the study...</p>;
  if (study.isError || !study.data) return <p className="text-sm text-destructive">{getErrorMessage(study.error)}</p>;
  return <StudyEditor study={study.data} onDeleted={onDeleted} />;
}

function StudyEditor({ study, onDeleted }: { study: SizingStudy; onDeleted: () => void }) {
  const [draft, setDraft] = useState<StudyDraft>(() => toDraft(study));
  const [dirty, setDirty] = useState(false);
  const checklist = useSizingChecklist(study.id);
  const { save, run, remove } = useSizingMutations();
  const { errors } = toInputs(draft);

  // A run or save from elsewhere (another tab) replaced the study: show it unless edits are pending.
  useEffect(() => {
    if (!dirty) setDraft(toDraft(study));
  }, [study, dirty]);

  const onChange = (patch: Partial<StudyDraft>) => {
    setDraft(current => ({ ...current, ...patch }));
    setDirty(true);
  };
  const fail = (title: string) => (error: unknown) => toast({ title, description: getErrorMessage(error), variant: "destructive" });
  const onSave = () => {
    const { inputs } = toInputs(draft);
    save.mutate(
      { studyId: study.id, body: { name: draft.name.trim() || "Untitled study", inputs } },
      { onSuccess: () => setDirty(false), onError: fail("Could not save the study") },
    );
  };
  const onRun = () => run.mutate(study.id, { onError: fail("The sizing run failed") });
  const ready = checklist.data?.ready === true && !dirty;

  return (
    // Side by side only on wide screens: with the nav and Notes open, a laptop leaves too little
    // width for the form, its diagrams and the results next to the checklist.
    <div className="grid gap-6 2xl:grid-cols-[1fr_20rem]">
      <div className="order-last min-w-0 space-y-6 2xl:order-none">
        <StudyForm draft={draft} onChange={onChange} />
        {study.result ? (
          <>
            <SizingResults result={study.result} />
            <Button asChild size="sm" variant="outline" className="gap-1.5">
              <Link to={`/optimizer/sizing/formulation?study=${study.id}`}>
                <Sigma aria-hidden className="h-4 w-4" />Show the formulation
              </Link>
            </Button>
            <p className="text-sm text-muted-foreground">
              Sizing assumes the battery knows each month in advance. To see how the EMS would really run a size on this
              data, <Link to={`/optimizer/run?study=${study.id}`} className="font-medium text-foreground underline">run the optimization</Link>.
            </p>
          </>
        ) : (
          <p className="text-sm text-muted-foreground">No result yet: complete the checklist, save, then run.</p>
        )}
      </div>
      <aside className="space-y-4 2xl:sticky 2xl:top-4 2xl:self-start">
        <Card>
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Checklist</CardTitle>
            <CardDescription>What the optimizer needs before it can size this study (as saved).</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {checklist.data && <StudyChecklist checklist={checklist.data} />}
            {errors.length > 0 && (
              <ul className="list-disc space-y-1 pl-5 text-xs text-destructive">{errors.map(error => <li key={error}>{error}</li>)}</ul>
            )}
            <div className="flex flex-wrap gap-2">
              <Button size="sm" className="gap-1.5" onClick={onSave} disabled={!dirty || save.isPending || errors.length > 0}>
                {save.isPending ? <Loader2 aria-hidden className="h-4 w-4 animate-spin" /> : <Save aria-hidden className="h-4 w-4" />}Save
              </Button>
              <Button size="sm" variant="secondary" className="gap-1.5" onClick={onRun} disabled={!ready || run.isPending}>
                {run.isPending ? <Loader2 aria-hidden className="h-4 w-4 animate-spin" /> : <Play aria-hidden className="h-4 w-4" />}
                {run.isPending ? "Sizing..." : "Run sizing"}
              </Button>
              <AlertDialog>
                <AlertDialogTrigger asChild>
                  <Button size="sm" variant="ghost" className="gap-1.5"><Trash2 aria-hidden className="h-4 w-4" />Delete</Button>
                </AlertDialogTrigger>
                <AlertDialogContent>
                  <AlertDialogHeader>
                    <AlertDialogTitle>Delete "{study.name}"?</AlertDialogTitle>
                    <AlertDialogDescription>The study, its inputs and its result are deleted for everyone.</AlertDialogDescription>
                  </AlertDialogHeader>
                  <AlertDialogFooter>
                    <AlertDialogCancel>Cancel</AlertDialogCancel>
                    <AlertDialogAction onClick={() => remove.mutate(study.id, { onSuccess: onDeleted, onError: fail("Could not delete the study") })}>
                      Delete
                    </AlertDialogAction>
                  </AlertDialogFooter>
                </AlertDialogContent>
              </AlertDialog>
            </div>
            {dirty && <p className="text-xs text-muted-foreground">Unsaved changes: save before running. Saving clears the last result.</p>}
          </CardContent>
        </Card>
      </aside>
    </div>
  );
}
