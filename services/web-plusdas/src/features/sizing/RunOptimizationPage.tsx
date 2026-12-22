import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ChevronLeft, Check, ExternalLink } from "lucide-react";
import { getErrorMessage } from "@/api/client";
import type { SizingStudy, SizingStudyInputs } from "@/api/types/optimizer";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { TimeZoneCombobox } from "@/shared/components/TimeZoneCombobox";
import { US_TIME_ZONES } from "@/shared/lib/timeZones";
import { BacktestPanel } from "./components/BacktestPanel";
import { DataPreview } from "./components/DataPreview";
import { LoadSourceFields } from "./components/LoadSourceFields";
import { PvSourceFields } from "./components/PvSourceFields";
import { LoadExplainer, PvExplainer } from "./components/SectionExplainers";
import { Section } from "./components/StudyForm";
import { TariffPicker } from "./components/TariffPicker";
import { useSizingStudies, useSizingStudy } from "./hooks/useSizing";
import { studyGaps } from "./lib/backtest";
import { emptyDraft, toInputs, type StudyDraft } from "./lib/draft";

type Source = "study" | "inputs";

const US_ZONES = { region: "United States", zones: US_TIME_ZONES };
const DESCRIPTION =
  "Replays a battery on the data with the EMS optimizer re-planning as it would on site, seeing only a forecast, and bills it on the tariff.";

/** Run the EMS optimization (a backtest) on a sizing study's inputs or on inputs entered here.
 * The source and study are in the URL (?source=study&study=6). */
export default function RunOptimizationPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const source: Source = searchParams.get("source") === "inputs" ? "inputs" : "study";
  const studyParam = Number(searchParams.get("study"));
  const studyId = Number.isInteger(studyParam) && studyParam > 0 ? studyParam : null;

  const onSource = (value: string) => setSearchParams(value === "inputs" ? { source: "inputs" } : studyId ? { study: String(studyId) } : {});

  return (
    <div className="space-y-6 p-4 md:p-6">
      <header className="space-y-1">
        <Link to="/optimizer" className="inline-flex items-center text-xs text-muted-foreground hover:text-foreground">
          <ChevronLeft aria-hidden className="h-3.5 w-3.5" />Optimizer
        </Link>
        <h1 className="text-2xl font-semibold">Run optimization</h1>
        <p className="text-sm text-muted-foreground">
          How a battery would really run: the EMS plans from a forecast and re-plans as the day goes, against no battery and
          perfect hindsight.
        </p>
      </header>

      <Tabs value={source} onValueChange={onSource}>
        <TabsList>
          <TabsTrigger value="study">From a sizing study</TabsTrigger>
          <TabsTrigger value="inputs">Enter inputs</TabsTrigger>
        </TabsList>
        <TabsContent value="study" className="mt-4">
          <FromStudy studyId={studyId} onStudy={id => setSearchParams({ study: String(id) })} />
        </TabsContent>
        <TabsContent value="inputs" className="mt-4">
          <FromInputs />
        </TabsContent>
      </Tabs>
    </div>
  );
}

/** A saved study's load, PV, tariff, grid limits and battery performance; its result's sizes to pick from. */
function FromStudy({ studyId, onStudy }: { studyId: number | null; onStudy: (studyId: number) => void }) {
  const studies = useSizingStudies();
  const study = useSizingStudy(studyId);

  return (
    <div className="space-y-4">
      <div className="max-w-sm space-y-1">
        <Label htmlFor="run-study" className="text-xs text-muted-foreground">Sizing study</Label>
        <Select value={studyId ? String(studyId) : ""} onValueChange={value => onStudy(Number(value))}>
          <SelectTrigger id="run-study" className="h-8 text-sm"><SelectValue placeholder="Pick a study" /></SelectTrigger>
          <SelectContent>
            {studies.data?.map(item => (
              <SelectItem key={item.id} value={String(item.id)}>
                {item.name} (#{item.id}){item.ran_at ? "" : ", not sized yet"}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        {studies.isError && <p className="text-xs text-destructive">{getErrorMessage(studies.error)}</p>}
        {studies.data?.length === 0 && (
          <p className="text-xs text-muted-foreground">
            No studies yet: make one in the <Link to="/optimizer/sizing" className="underline">sizing tool</Link>, or enter inputs here.
          </p>
        )}
      </div>
      {studyId !== null && study.isLoading && <p className="text-sm text-muted-foreground">Loading the study...</p>}
      {study.isError && <p className="text-sm text-destructive">{getErrorMessage(study.error)}</p>}
      {study.data && <StudyRun study={study.data} />}
    </div>
  );
}

/** The chosen study: what it still lacks, with one click to it in the sizing tool, or the run. */
function StudyRun({ study }: { study: SizingStudy }) {
  const gaps = studyGaps(study.inputs);
  const openStudy = (
    <Button asChild size="sm" variant={gaps.length > 0 ? "default" : "outline"} className="gap-1.5">
      <Link to={`/optimizer/sizing?study=${study.id}`}>
        <ExternalLink aria-hidden className="h-4 w-4" />Open the study to finish it
      </Link>
    </Button>
  );

  if (gaps.length > 0) {
    return (
      <div className="space-y-3 rounded-md border border-amber-500/50 bg-amber-500/10 p-4">
        <p className="text-sm">
          <span className="font-medium">{study.name}</span> can't be optimized yet: it has no {gaps.join(' and no ')}.
          Add {gaps.length > 1 ? "them" : "it"} in the sizing tool and save, then come back.
        </p>
        {openStudy}
      </div>
    );
  }
  return (
    <>
      <p className="text-xs text-muted-foreground">
        Uses the study as saved: its load, PV, tariff, grid limits and battery performance.{" "}
        <Link to={`/optimizer/sizing?study=${study.id}`} className="underline">Open it in the sizing tool</Link>.
      </p>
      <BacktestPanel
        // Keyed on the study and its run: another study or a new result resets the size and dates.
        key={`${study.id}-${study.result?.ran_at ?? ""}`}
        inputs={study.inputs}
        sizes={study.result?.candidates ?? []}
        featuredIndex={study.result?.featured_index ?? null}
        title={study.name}
        description={DESCRIPTION}
        fixAction={openStudy}
      />
    </>
  );
}

/** Inputs entered on the page, not saved: the same load and PV sources as a sizing study, a
 * tariff, grid limits and the battery's performance. "Use these inputs" reads the data. */
function FromInputs() {
  const [draft, setDraft] = useState<StudyDraft>(() => emptyDraft("Optimization inputs"));
  const [applied, setApplied] = useState<SizingStudyInputs | null>(null);
  const [dirty, setDirty] = useState(true);
  const { inputs, errors } = toInputs(draft);
  const missing = [
    ...errors,
    ...(inputs.load ? [] : ["Give a load profile."]),
    ...(inputs.tariff ? [] : ["Pick a tariff: the optimization bills against it."]),
  ];

  const onChange = (patch: Partial<StudyDraft>) => {
    setDraft(current => ({ ...current, ...patch }));
    setDirty(true);
  };
  const field = (key: "importLimitKw" | "exportLimitKw" | "efficiencyPct" | "minSocPct" | "maxSocPct", label: string, hint?: string) => (
    <div className="space-y-1">
      <Label htmlFor={`run-${key}`} className="text-xs text-muted-foreground">{label}</Label>
      <Input id={`run-${key}`} inputMode="decimal" className="h-8 text-sm" value={draft[key]} placeholder={hint} onChange={event => onChange({ [key]: event.target.value })} />
    </div>
  );

  return (
    <div className="space-y-4">
      <Section title="Billing time zone" description="The tariff's hours and the replayed days are in this zone.">
        <div className="max-w-sm">
          <TimeZoneCombobox
            id="run-timezone"
            value={draft.timezone}
            onChange={timezone => onChange({ timezone })}
            emptyLabel="The historian site's zone (else UTC)"
            only={US_ZONES}
            className="h-8 text-sm"
          />
        </div>
      </Section>
      <Section
        title="Load profile"
        description={draft.pvKind === "none" ? "The site's net grid import." : "The site's consumption before PV."}
        how={<LoadExplainer />}
        data={<DataPreview draft={draft} />}
      >
        <LoadSourceFields draft={draft} onChange={onChange} />
      </Section>
      <Section title="PV" description="Optional. The site's PV generation, on the load's dates." how={<PvExplainer />}>
        <PvSourceFields draft={draft} onChange={onChange} />
      </Section>
      <Section title="Tariff" description="The utility rate the site is billed on.">
        <TariffPicker tariffId={draft.tariffId} version={draft.tariffVersion} onChange={(tariffId, tariffVersion) => onChange({ tariffId, tariffVersion })} />
      </Section>
      <Section title="Grid and battery" description="Grid limits are optional (empty: no limit). The battery's size is picked when you run.">
        <div className="grid gap-3 sm:grid-cols-3">
          {field("importLimitKw", "Import limit, kW", "e.g. 500")}
          {field("exportLimitKw", "Export limit, kW", "0 = no export")}
          {field("efficiencyPct", "Round-trip efficiency %")}
          {field("minSocPct", "Min SOC %")}
          {field("maxSocPct", "Max SOC %")}
        </div>
      </Section>

      {missing.length > 0 && <ul className="list-disc space-y-1 pl-5 text-xs text-destructive">{missing.map(error => <li key={error}>{error}</li>)}</ul>}
      <div className="flex flex-wrap items-center gap-3">
        <Button
          size="sm"
          className="gap-1.5"
          disabled={missing.length > 0 || !dirty}
          onClick={() => {
            setApplied(inputs);
            setDirty(false);
          }}
        >
          <Check aria-hidden className="h-4 w-4" />Use these inputs
        </Button>
        {applied && dirty && <span className="text-xs text-muted-foreground">Changed since the last use: use them again to run on them.</span>}
      </div>

      {applied && <BacktestPanel inputs={applied} title="Optimization" description={DESCRIPTION} />}
    </div>
  );
}
