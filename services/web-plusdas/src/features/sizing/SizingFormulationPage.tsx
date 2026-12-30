import { Link, useSearchParams } from "react-router-dom";
import { CheckCircle2, ChevronLeft, CircleSlash, Loader2, XCircle } from "lucide-react";
import { getErrorMessage } from "@/api/client";
import type { SizingFormulation } from "@/api/types/optimizer";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { cn } from "@/lib/utils";
import { ConstraintList, FormulationSection, Maths, NotesList, ParameterTable } from "./components/formulation/FormulationParts";
import { useSizingFormulation } from "./hooks/useFormulation";
import { formatAmount, formatKw, formatPct } from "./lib/results";

const MODE_LABELS: Record<SizingFormulation["mode"], string> = {
  shave_peaks: "Shave each month's peak",
  hold_limit: "Hold the import limit",
  hold_limit_pv_first: "Hold the import limit, PV first",
  self_consumption: "PV self-consumption",
};

/** What the sizing tool solves for a study's last run: the sizes tried, the dispatch rules each
 * slot follows (with the featured size's numbers) and the selection rule. The study is in the
 * URL (?study=). */
export default function SizingFormulationPage() {
  const [searchParams] = useSearchParams();
  const studyParam = Number(searchParams.get("study"));
  const studyId = Number.isInteger(studyParam) && studyParam > 0 ? studyParam : null;
  const formulation = useSizingFormulation(studyId);

  return (
    <div className="space-y-6 p-4 md:p-6">
      <header className="space-y-1">
        <Link
          to={studyId ? `/optimizer/sizing?study=${studyId}` : "/optimizer/sizing"}
          className="inline-flex items-center text-xs text-muted-foreground hover:text-foreground"
        >
          <ChevronLeft aria-hidden className="h-3.5 w-3.5" />BESS Sizing
        </Link>
        <h1 className="text-2xl font-semibold">What the sizing tool solves</h1>
        <p className="text-sm text-muted-foreground">The search behind the study's last run, with its numbers.</p>
      </header>
      {studyId === null && <p className="text-sm text-muted-foreground">Open this page from a study's result.</p>}
      {formulation.isLoading && <p className="flex items-center gap-2 text-sm text-muted-foreground"><Loader2 aria-hidden className="h-4 w-4 animate-spin" />Reading the study...</p>}
      {formulation.isError && <p className="text-sm text-destructive">{getErrorMessage(formulation.error)}</p>}
      {formulation.data && <Formulation formulation={formulation.data} />}
    </div>
  );
}

function Formulation({ formulation }: { formulation: SizingFormulation }) {
  return (
    <div className="space-y-6">
      <FormulationSection
        title={formulation.study_name}
        description={`Run ${new Date(formulation.ran_at).toLocaleString()} · ${formulation.slot_count.toLocaleString()} slots of ${formulation.slot_hours * 60} min · ${formulation.timezone} · mode: ${MODE_LABELS[formulation.mode]}`}
      >
        {formulation.summary.map(line => <p key={line} className="text-sm">{line}</p>)}
      </FormulationSection>

      <FormulationSection title="Decision" description={formulation.candidate_basis}>
        <Maths className="text-sm">{formulation.decision}</Maths>
        <CandidateTable formulation={formulation} />
      </FormulationSection>

      <FormulationSection title="Objective: the selection rule" description="Applied in order to the sizes' simulated years.">
        <ol className="space-y-3">
          {formulation.selection.map((step, index) => (
            <li key={step.rule} className={cn("space-y-1 border-l-2 pl-3", step.applies ? "border-primary/60" : "border-muted")}>
              <p className="flex items-start gap-2 text-sm">
                {step.applies ? (
                  <CheckCircle2 aria-label="Applies" className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                ) : (
                  <CircleSlash aria-label="Doesn't apply" className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground" />
                )}
                <span>({index + 1}) {step.rule}</span>
              </p>
              <p className="pl-6 text-xs text-muted-foreground">{step.detail}</p>
            </li>
          ))}
        </ol>
      </FormulationSection>

      <FormulationSection title="Parameters" description="The study's and the featured size's numbers.">
        <ParameterTable parameters={formulation.parameters} />
      </FormulationSection>

      <FormulationSection
        title="Constraints: the dispatch rules"
        description="What every slot of the year follows, for the featured size: general form, then with its numbers (green)."
      >
        <ConstraintList constraints={formulation.constraints} rowsOf={constraint => constraint.instances} />
      </FormulationSection>

      <FormulationSection title="Notes">
        <NotesList notes={formulation.notes} />
      </FormulationSection>
    </div>
  );
}

function CandidateTable({ formulation }: { formulation: SizingFormulation }) {
  return (
    <div className="max-h-96 overflow-auto rounded border">
      <Table>
        <TableHeader className="sticky top-0 bg-background">
          <TableRow>
            <TableHead>#</TableHead>
            <TableHead className="text-right">P</TableHead>
            <TableHead className="text-right">E</TableHead>
            <TableHead>Meets the limits</TableHead>
            <TableHead className="text-right">Capex</TableHead>
            <TableHead className="text-right">NPV</TableHead>
            <TableHead className="text-right">Self-consumption</TableHead>
            <TableHead className="text-right">Avg peak reduction</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {formulation.candidates.map(row => (
            <TableRow key={row.index} className={cn("text-xs", row.index === formulation.selected_index && "bg-primary/10 font-medium")}>
              <TableCell className="font-mono">#{row.index}{row.index === formulation.selected_index ? " (featured)" : ""}</TableCell>
              <TableCell className="text-right">{formatKw(row.power_kw)}</TableCell>
              <TableCell className="text-right">{formatKw(row.energy_kwh, "kWh")}</TableCell>
              <TableCell>
                {row.meets_limits === null ? (
                  <span className="text-muted-foreground">no limit</span>
                ) : row.meets_limits ? (
                  <CheckCircle2 aria-label="Meets the limits" className="h-4 w-4 text-emerald-600" />
                ) : (
                  <XCircle aria-label="Doesn't meet the limits" className="h-4 w-4 text-destructive" />
                )}
              </TableCell>
              <TableCell className="text-right">{formatAmount(row.capex)}</TableCell>
              <TableCell className="text-right">{formatAmount(row.npv)}</TableCell>
              <TableCell className="text-right">{formatPct(row.self_consumption_pct)}</TableCell>
              <TableCell className="text-right">{formatKw(row.average_peak_reduction_kw)}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
