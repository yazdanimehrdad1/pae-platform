import { useMemo, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { ChevronLeft, ChevronRight, Loader2 } from "lucide-react";
import { getErrorMessage } from "@/api/client";
import type { BacktestRequest, LpFormulation } from "@/api/types/optimizer";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { cn } from "@/lib/utils";
import {
  ConstraintList,
  FormulationSection,
  NotesList,
  ObjectiveTerms,
  ParameterTable,
  VariableTable,
} from "./components/formulation/FormulationParts";
import { HoverExplain, ObjectiveExplanation, ProofExplanation, ReplanExplanation } from "./components/formulation/Explainers";
import { HorizonChart } from "./components/formulation/HorizonChart";
import { ObjectiveWaterfall } from "./components/formulation/ObjectiveWaterfall";
import { OptimalityProof } from "./components/formulation/OptimalityProof";
import { useLpFormulation } from "./hooks/useFormulation";
import { clampSlot, instancesAt, isFormulationState, replanStarts, slotRows } from "./lib/formulation";

/** What the EMS optimizer solves at one re-plan of a run, written out with its numbers. Opened
 * from a Run optimization result, which hands over its request (router state). */
export default function LpFormulationPage() {
  const location = useLocation();
  const request = isFormulationState(location.state) ? location.state.request : null;
  const [solveIndex, setSolveIndex] = useState(0);
  const formulation = useLpFormulation(request, solveIndex);

  return (
    <div className="space-y-6 p-4 md:p-6">
      <header className="space-y-1">
        <Link to="/optimizer/run" className="inline-flex items-center text-xs text-muted-foreground hover:text-foreground">
          <ChevronLeft aria-hidden className="h-3.5 w-3.5" />Run optimization
        </Link>
        <h1 className="text-2xl font-semibold">What the optimizer solves</h1>
        <p className="text-sm text-muted-foreground">
          The linear program the EMS solves at one re-plan of the run, with every number it was given.
        </p>
      </header>

      {request === null ? (
        <p className="text-sm text-muted-foreground">
          Open this page from a result: <Link to="/optimizer/run" className="underline">run the optimization</Link>, then
          "Show the formulation".
        </p>
      ) : (
        <>
          {formulation.isError && <p className="text-sm text-destructive">{getErrorMessage(formulation.error)}</p>}
          {formulation.isLoading && <p className="flex items-center gap-2 text-sm text-muted-foreground"><Loader2 aria-hidden className="h-4 w-4 animate-spin" />Replaying the run to this re-plan...</p>}
          {formulation.data && (
            <Formulation
              key={formulation.data.solve_index}
              request={request}
              formulation={formulation.data}
              loading={formulation.isFetching}
              onSolve={setSolveIndex}
            />
          )}
        </>
      )}
    </div>
  );
}

function Formulation({ request, formulation, loading, onSolve }: {
  request: BacktestRequest;
  formulation: LpFormulation;
  loading: boolean;
  onSolve: (solveIndex: number) => void;
}) {
  const [slot, setSlot] = useState(0);
  const timeZone = formulation.timezone;
  const format = useMemo(() => {
    const full = new Intl.DateTimeFormat(undefined, { timeZone, month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
    const time = new Intl.DateTimeFormat(undefined, { timeZone, hour: "2-digit", minute: "2-digit" });
    return { full: (value: number) => full.format(value), time: (value: number) => time.format(value) };
  }, [timeZone]);
  const starts = useMemo(
    () => replanStarts(request.start, formulation.solve_count, formulation.resolve_every_minutes),
    [request.start, formulation.solve_count, formulation.resolve_every_minutes],
  );
  const rows = useMemo(() => slotRows(formulation), [formulation]);
  const index = formulation.solve_index;
  const pickSlot = (value: number) => setSlot(clampSlot(value, formulation.slot_count));
  const horizonHours = formulation.slot_count * formulation.slot_hours;

  return (
    <div className="space-y-6">
      <FormulationSection
        title="The problem"
        description={`Times in ${timeZone}. Solver: ${formulation.solver}.`}
        actions={
          <div className="flex flex-wrap items-end gap-2">
            <div className="space-y-1">
              <div className="flex items-center gap-1">
                <Label htmlFor="formulation-replan" className="text-xs text-muted-foreground">Re-plan ({formulation.solve_count} in the run)</Label>
                <HoverExplain label="What a re-plan is" title="Re-plans: a rolling horizon">
                  <ReplanExplanation horizonHours={horizonHours} resolveMinutes={formulation.resolve_every_minutes} solveCount={formulation.solve_count} />
                </HoverExplain>
              </div>
              <div className="flex items-center gap-1">
                <Button size="icon" variant="outline" className="h-8 w-8" aria-label="Previous re-plan" disabled={index === 0 || loading} onClick={() => onSolve(index - 1)}>
                  <ChevronLeft aria-hidden className="h-4 w-4" />
                </Button>
                <Select value={String(index)} onValueChange={value => onSolve(Number(value))}>
                  <SelectTrigger id="formulation-replan" className="h-8 w-52 text-sm"><SelectValue /></SelectTrigger>
                  <SelectContent>
                    {starts.map((start, position) => (
                      <SelectItem key={start} value={String(position)}>#{position + 1} · {format.full(start)}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <Button size="icon" variant="outline" className="h-8 w-8" aria-label="Next re-plan" disabled={index >= formulation.solve_count - 1 || loading} onClick={() => onSolve(index + 1)}>
                  <ChevronRight aria-hidden className="h-4 w-4" />
                </Button>
                {loading && <Loader2 aria-label="Loading" className="h-4 w-4 animate-spin text-muted-foreground" />}
              </div>
            </div>
          </div>
        }
      >
        {formulation.summary.map(line => <p key={line} className="text-sm">{line}</p>)}
      </FormulationSection>

      <FormulationSection
        title="Objective"
        titleHelp={<HoverExplain label="What the objective is" title="The objective"><ObjectiveExplanation /></HoverExplain>}
        description="What the solver minimises, in $ over the horizon."
      >
        <ObjectiveWaterfall terms={formulation.objective} total={formulation.objective_value} />
        <ObjectiveTerms terms={formulation.objective} total={formulation.objective_value} />
      </FormulationSection>

      <FormulationSection title="Decision variables" description="What the solver chooses (t: slot of the horizon, b: battery, p: demand period).">
        <VariableTable variables={formulation.variables} />
      </FormulationSection>

      <FormulationSection title="Parameters" description="The numbers the problem is built from.">
        <ParameterTable parameters={formulation.parameters} />
        {formulation.batteries.length > 0 && <BatteryTable formulation={formulation} />}
        {formulation.demand_periods.length > 0 && <DemandTable formulation={formulation} />}
      </FormulationSection>

      <FormulationSection
        title="Per-slot parameters"
        description="The inputs of every slot. Zoom out to see the run around this re-plan; pick a row (or click the chart) to see that slot's constraints below."
      >
        <HorizonChart formulation={formulation} slot={slot} onPickSlot={pickSlot} formatTime={format.full} />
        <div className="max-h-72 overflow-auto rounded border">
          <Table>
            <TableHeader className="sticky top-0 bg-background">
              <TableRow>
                <TableHead>t</TableHead>
                <TableHead>Time</TableHead>
                <TableHead className="text-right">load[t] kW</TableHead>
                <TableHead className="text-right">pv[t] kW</TableHead>
                <TableHead className="text-right">import_price[t]</TableHead>
                <TableHead className="text-right">export_price[t]</TableHead>
                <TableHead>Demand periods</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map(row => (
                <TableRow
                  key={row.slot}
                  onClick={() => pickSlot(row.slot)}
                  className={cn("cursor-pointer font-mono text-xs", row.slot === slot && "bg-primary/10")}
                >
                  <TableCell>{row.slot}</TableCell>
                  <TableCell className="whitespace-nowrap">{format.full(row.time)}</TableCell>
                  <TableCell className="text-right">{row.loadKw}</TableCell>
                  <TableCell className="text-right">{row.pvKw}</TableCell>
                  <TableCell className="text-right">{row.importPrice}</TableCell>
                  <TableCell className="text-right">{row.exportPrice}</TableCell>
                  <TableCell>{row.periods.join(", ")}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </FormulationSection>

      <FormulationSection
        title="Constraints"
        description="Each constraint's general form, then its rows with numbers for the slot picked (green)."
        actions={
          <div className="space-y-1">
            <Label htmlFor="formulation-slot" className="text-xs text-muted-foreground">Slot t (0 to {formulation.slot_count - 1})</Label>
            <div className="flex items-center gap-1">
              <Button size="icon" variant="outline" className="h-8 w-8" aria-label="Previous slot" disabled={slot === 0} onClick={() => pickSlot(slot - 1)}>
                <ChevronLeft aria-hidden className="h-4 w-4" />
              </Button>
              <Input id="formulation-slot" inputMode="numeric" className="h-8 w-20 text-sm" value={String(slot)} onChange={event => pickSlot(Number(event.target.value))} />
              <Button size="icon" variant="outline" className="h-8 w-8" aria-label="Next slot" disabled={slot >= formulation.slot_count - 1} onClick={() => pickSlot(slot + 1)}>
                <ChevronRight aria-hidden className="h-4 w-4" />
              </Button>
              <span className="text-xs text-muted-foreground">{rows[slot] ? format.full(rows[slot].time) : ""}</span>
            </div>
          </div>
        }
      >
        <ConstraintList
          constraints={formulation.constraints}
          rowsOf={constraint => instancesAt(constraint, slot)}
          emptyRows="No row at this slot (outside the demand period's hours)."
        />
      </FormulationSection>

      <FormulationSection
        title="Proof of optimality"
        titleHelp={<HoverExplain label="What convex and global minimum mean" title="Convex: no local minimum to get stuck in"><ProofExplanation /></HoverExplain>}
        description="An LP is convex, so a local minimum is the global one; the solver's duality gap shows it reached it."
      >
        <OptimalityProof optimality={formulation.optimality} horizonHours={horizonHours} slotTime={slotIndex => (rows[slotIndex] ? format.full(rows[slotIndex].time) : "")} />
      </FormulationSection>

      <FormulationSection title="Notes">
        <NotesList notes={formulation.notes} />
      </FormulationSection>
    </div>
  );
}

function BatteryTable({ formulation }: { formulation: LpFormulation }) {
  return (
    <div className="overflow-x-auto">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>b</TableHead>
            <TableHead>Battery</TableHead>
            <TableHead className="text-right">power_kw[b]</TableHead>
            <TableHead className="text-right">min_kwh[b]</TableHead>
            <TableHead className="text-right">max_kwh[b]</TableHead>
            <TableHead className="text-right">charge_efficiency[b]</TableHead>
            <TableHead className="text-right">discharge_loss[b]</TableHead>
            <TableHead className="text-right">initial_soc_kwh[b]</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {formulation.batteries.map((battery, index) => (
            <TableRow key={battery.name} className="font-mono text-xs">
              <TableCell>{index}</TableCell>
              <TableCell className="font-sans text-sm">{battery.name} ({battery.energy_kwh} kWh)</TableCell>
              <TableCell className="text-right">{battery.power_kw}</TableCell>
              <TableCell className="text-right">{round(battery.min_kwh)}</TableCell>
              <TableCell className="text-right">{round(battery.max_kwh)}</TableCell>
              <TableCell className="text-right">{round(battery.charge_efficiency)}</TableCell>
              <TableCell className="text-right">{round(1 / battery.discharge_efficiency)}</TableCell>
              <TableCell className="text-right">{round(battery.initial_soc_kwh)}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

function DemandTable({ formulation }: { formulation: LpFormulation }) {
  return (
    <div className="overflow-x-auto">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>p</TableHead>
            <TableHead>Demand charge</TableHead>
            <TableHead>Month</TableHead>
            <TableHead className="text-right">rate_per_kw[p] $/kW</TableHead>
            <TableHead className="text-right">month_to_date_peak_kw[p]</TableHead>
            <TableHead className="text-right">Slots in the horizon</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {formulation.demand_periods.map(period => (
            <TableRow key={period.symbol} className="font-mono text-xs">
              <TableCell>{period.symbol}</TableCell>
              <TableCell>{period.charge}</TableCell>
              <TableCell>{period.billing_month}</TableCell>
              <TableCell className="text-right">{round(period.rate_per_kw)}</TableCell>
              <TableCell className="text-right">{round(period.month_to_date_peak_kw)}</TableCell>
              <TableCell className="text-right">{period.slots.length}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

function round(value: number): string {
  return String(Number(value.toPrecision(6)));
}
