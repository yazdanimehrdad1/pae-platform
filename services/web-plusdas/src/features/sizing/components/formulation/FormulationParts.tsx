import type { ReactNode } from "react";
import type {
  ConstraintInstance,
  FormulationConstraint,
  FormulationParameter,
  FormulationTerm,
  FormulationVariable,
} from "@/api/types/optimizer";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { cn } from "@/lib/utils";
import { parameterValue } from "../../lib/formulation";
import { formatAmount } from "../../lib/results";

// The building blocks of the formulation pages (the LP and the sizing search): sections, the
// maths in monospace, and the tables of parameters, variables, objective terms and constraints.

export function FormulationSection({ title, titleHelp, description, actions, children }: {
  title: string;
  /** A help card next to the title (a HoverExplain). */
  titleHelp?: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
}) {
  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1.5">
            <div className="flex items-center gap-1.5">
              <CardTitle className="text-base">{title}</CardTitle>
              {titleHelp}
            </div>
            {description && <CardDescription>{description}</CardDescription>}
          </div>
          {actions}
        </div>
      </CardHeader>
      <CardContent className="space-y-3">{children}</CardContent>
    </Card>
  );
}

/** Maths as the optimizer writes it: monospace, wrapping on narrow screens. */
export function Maths({ children, className }: { children: ReactNode; className?: string }) {
  return <code className={cn("block whitespace-pre-wrap break-words rounded bg-muted px-2 py-1 font-mono text-xs", className)}>{children}</code>;
}

export function ParameterTable({ parameters }: { parameters: FormulationParameter[] }) {
  return (
    <div className="overflow-x-auto">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Symbol</TableHead>
            <TableHead>Meaning</TableHead>
            <TableHead className="text-right">Value</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {parameters.map(parameter => (
            <TableRow key={parameter.symbol}>
              <TableCell className="font-mono text-xs">{parameter.symbol}</TableCell>
              <TableCell className="text-sm">{parameter.meaning}</TableCell>
              <TableCell className={cn("whitespace-nowrap text-right font-mono text-xs", parameter.value == null && "text-muted-foreground")}>
                {parameterValue(parameter)}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

export function VariableTable({ variables }: { variables: FormulationVariable[] }) {
  return (
    <div className="overflow-x-auto">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Variable</TableHead>
            <TableHead>Meaning</TableHead>
            <TableHead>Domain</TableHead>
            <TableHead className="text-right">How many</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {variables.map(variable => (
            <TableRow key={variable.symbol}>
              <TableCell className="whitespace-nowrap font-mono text-xs">{variable.symbol}</TableCell>
              <TableCell className="text-sm">{variable.meaning}{variable.unit ? ` (${variable.unit})` : ""}</TableCell>
              <TableCell className="font-mono text-xs">{variable.domain}</TableCell>
              <TableCell className="text-right font-mono text-xs">{variable.count.toLocaleString()}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}

/** The objective, one term per block: general form, the same with numbers, what it does, and its
 * value at the solution. */
export function ObjectiveTerms({ terms, total }: { terms: FormulationTerm[]; total: number }) {
  return (
    <div className="space-y-4">
      <Maths className="text-sm">minimise   {terms.map(term => term.name).join("  +  ")}</Maths>
      {terms.map(term => (
        <div key={term.name} className="space-y-1.5 border-l-2 border-primary/40 pl-3">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <span className="text-sm font-medium">{term.name}</span>
            {term.value != null && (
              <span className="font-mono text-xs text-muted-foreground">at the solution: {formatAmount(term.value)}</span>
            )}
          </div>
          <Maths>{term.expression}</Maths>
          <Maths className="bg-emerald-500/10">{term.with_values}</Maths>
          <p className="text-xs text-muted-foreground">{term.description}</p>
        </div>
      ))}
      <p className="text-sm">
        Objective at the solution: <span className="font-mono font-medium">{formatAmount(total)}</span>
      </p>
    </div>
  );
}

/** Each constraint: its general form, scope and meaning, and its rows with numbers (for one slot
 * when `rowsOf` picks them). */
export function ConstraintList({ constraints, rowsOf, emptyRows }: {
  constraints: FormulationConstraint[];
  rowsOf: (constraint: FormulationConstraint) => ConstraintInstance[];
  emptyRows?: string;
}) {
  return (
    <ol className="space-y-4">
      {constraints.map((constraint, index) => {
        const rows = rowsOf(constraint);
        return (
          <li key={constraint.name} className="space-y-1.5 border-l-2 border-primary/40 pl-3">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <span className="text-sm font-medium">({index + 1}) {constraint.name}</span>
              <span className="text-xs text-muted-foreground">{constraint.scope} · {constraint.instances.length.toLocaleString()} rows</span>
            </div>
            <Maths>{constraint.expression}</Maths>
            {rows.length > 0 ? (
              rows.map(row => (
                <Maths key={`${row.battery ?? ""}-${row.slot ?? ""}-${row.text}`} className="bg-emerald-500/10">
                  {row.text}
                </Maths>
              ))
            ) : (
              emptyRows && <p className="text-xs italic text-muted-foreground">{emptyRows}</p>
            )}
            <p className="text-xs text-muted-foreground">{constraint.description}</p>
          </li>
        );
      })}
    </ol>
  );
}

export function NotesList({ notes }: { notes: string[] }) {
  if (notes.length === 0) return null;
  return <ul className="list-disc space-y-1 pl-5 text-xs text-muted-foreground">{notes.map(note => <li key={note}>{note}</li>)}</ul>;
}
