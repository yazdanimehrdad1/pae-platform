import { CheckCircle2, CircleHelp, XCircle } from "lucide-react";
import type { LpOptimality, OptimalityCheck } from "@/api/types/optimizer";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { formatResidual } from "../../lib/formulation";
import { formatAmount } from "../../lib/results";
import { HoverExplain, ProvenExplanation, SimultaneousExplanation } from "./Explainers";
import { NotesList } from "./FormulationParts";

// The solver's evidence that a re-plan's answer is the global minimum of its LP: the status,
// the duality gap and the two infeasibilities, and the slots (if any) where the LP charged and
// discharged a battery at once.

function CheckIcon({ check }: { check: OptimalityCheck }) {
  if (check.passed === null) return <CircleHelp aria-label="Not reported" className="h-4 w-4 text-muted-foreground" />;
  if (check.passed) return <CheckCircle2 aria-label="Passes" className="h-4 w-4 text-emerald-600" />;
  return <XCircle aria-label="Fails" className="h-4 w-4 text-destructive" />;
}

export function OptimalityProof({ optimality, horizonHours, slotTime }: {
  optimality: LpOptimality;
  horizonHours: number;
  slotTime: (slot: number) => string;
}) {
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <HoverExplain
          label="What proven global minimum means"
          title="How the solver proves it found the best"
          trigger={
            <button type="button" className="cursor-help">
              <Badge variant={optimality.proven_optimal ? "default" : "destructive"}>
                {optimality.proven_optimal ? "Proven global minimum" : "Not proven"}
              </Badge>
            </button>
          }
        >
          <ProvenExplanation horizonHours={horizonHours} />
        </HoverExplain>
        <HoverExplain
          label="What charge and discharge at once means"
          title="Charging and discharging at once"
          trigger={
            <button type="button" className="cursor-help">
              <Badge variant={optimality.relaxation_exact ? "secondary" : "outline"}>
                {optimality.relaxation_exact ? "No charge and discharge at once" : `Charge and discharge at once in ${optimality.simultaneous.length} slot(s)`}
              </Badge>
            </button>
          }
        >
          <SimultaneousExplanation />
        </HoverExplain>
        <span className="text-muted-foreground">
          {optimality.solver} ended <span className="font-mono">{optimality.status}</span>
          {optimality.iterations !== null && optimality.iterations !== undefined && ` after ${optimality.iterations} iterations`}
          ; objective it minimised {formatAmount(optimality.solver_objective)}
        </span>
      </div>

      <div className="overflow-x-auto">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-8"><span className="sr-only">Result</span></TableHead>
              <TableHead>Check</TableHead>
              <TableHead className="text-right">Value</TableHead>
              <TableHead className="text-right">Passes at or below</TableHead>
              <TableHead>What it means</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {optimality.checks.map(check => (
              <TableRow key={check.name}>
                <TableCell><CheckIcon check={check} /></TableCell>
                <TableCell className="text-sm">{check.name}</TableCell>
                <TableCell className="text-right font-mono text-xs">{formatResidual(check.value)}</TableCell>
                <TableCell className="text-right font-mono text-xs">{formatResidual(check.limit)}</TableCell>
                <TableCell className="text-xs text-muted-foreground">{check.meaning}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      {optimality.simultaneous.length > 0 && (
        <div className="max-h-64 overflow-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Battery</TableHead>
                <TableHead>Slot t</TableHead>
                <TableHead>Time</TableHead>
                <TableHead className="text-right">charge (kW)</TableHead>
                <TableHead className="text-right">discharge (kW)</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {optimality.simultaneous.map(use => (
                <TableRow key={`${use.battery}-${use.slot}`}>
                  <TableCell className="text-sm">{use.battery}</TableCell>
                  <TableCell className="font-mono text-xs">{use.slot}</TableCell>
                  <TableCell className="text-xs">{slotTime(use.slot)}</TableCell>
                  <TableCell className="text-right font-mono text-xs">{use.charge_kw.toFixed(2)}</TableCell>
                  <TableCell className="text-right font-mono text-xs">{use.discharge_kw.toFixed(2)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}

      <NotesList notes={optimality.explanation} />
    </div>
  );
}
