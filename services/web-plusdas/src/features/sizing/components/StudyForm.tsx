import type { ReactNode } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { LoadSourceFields } from "./LoadSourceFields";
import type { StudyDraft } from "../lib/draft";

interface Props {
  draft: StudyDraft;
  onChange: (patch: Partial<StudyDraft>) => void;
}

type NumberField = {
  [Key in keyof StudyDraft]: StudyDraft[Key] extends string ? Key : never;
}[keyof StudyDraft];

/** Everything a study needs, as the user enters it. Nothing is prefilled from anywhere but the
 * technical and finance defaults of a new study. */
export function StudyForm({ draft, onChange }: Props) {
  const field = (key: NumberField, label: string, hint?: string) => (
    <div className="space-y-1">
      <Label htmlFor={`sizing-${key}`} className="text-xs text-muted-foreground">{label}</Label>
      <Input
        id={`sizing-${key}`}
        inputMode="decimal"
        className="h-8 text-sm"
        value={draft[key]}
        placeholder={hint}
        onChange={event => onChange({ [key]: event.target.value })}
      />
    </div>
  );

  return (
    <div className="space-y-4">
      <Section title="Study">
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="space-y-1">
            <Label htmlFor="sizing-name" className="text-xs text-muted-foreground">Name</Label>
            <Input id="sizing-name" className="h-8 text-sm" value={draft.name} onChange={event => onChange({ name: event.target.value })} />
          </div>
          {field("timezone", "Billing time zone (IANA)", "Empty: the site's, or UTC")}
        </div>
      </Section>

      <Section title="Load profile" description="The site's net grid import, which the battery shaves. A full year is best.">
        <LoadSourceFields draft={draft} onChange={onChange} />
      </Section>

      <Section title="Tariff" description="Peak shaving pays back through the demand charge on each month's highest 15-minute import.">
        <div className="grid gap-3 sm:grid-cols-3">
          {field("demandCharge", "Demand charge per kW per month")}
          {field("energyPrice", "Energy price per kWh")}
          {field("exportPrice", "Export credit per kWh")}
        </div>
      </Section>

      <Section title="Battery" description="Installed cost and performance. Costs are required; the rest are common defaults.">
        <div className="grid gap-3 sm:grid-cols-3">
          {field("energyCost", "Cost per kWh (energy)")}
          {field("powerCost", "Cost per kW (power, PCS)")}
          {field("fixedCost", "Fixed cost")}
          {field("efficiencyPct", "Round-trip efficiency %")}
          {field("minSocPct", "Min SOC %")}
          {field("maxSocPct", "Max SOC %")}
          {field("omPct", "O&M per year, % of capex")}
          {field("fadePct", "Capacity fade per year %")}
        </div>
      </Section>

      <Section title="Finance">
        <div className="grid gap-3 sm:grid-cols-3">
          {field("lifetimeYears", "Lifetime (years)")}
          {field("discountRatePct", "Discount rate %")}
        </div>
      </Section>

      <Section title="Sizes to compare" description="Every power × energy pair is tried. Leave both empty to have them suggested from the profile's peak.">
        <div className="grid gap-3 sm:grid-cols-2">
          {field("powersKw", "Power, kW", "e.g. 100, 200, 300")}
          {field("energiesKwh", "Energy, kWh", "e.g. 200, 400, 800")}
        </div>
      </Section>
    </div>
  );
}

function Section({ title, description, children }: { title: string; description?: string; children: ReactNode }) {
  return (
    <Card>
      <CardHeader className="pb-3">
        <CardTitle className="text-base">{title}</CardTitle>
        {description && <CardDescription>{description}</CardDescription>}
      </CardHeader>
      <CardContent>{children}</CardContent>
    </Card>
  );
}
