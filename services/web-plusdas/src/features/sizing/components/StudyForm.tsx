import { useState, type ReactNode } from "react";
import { BarChart3, HelpCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { LoadSourceFields } from "./LoadSourceFields";
import { TimeZoneCombobox } from "@/shared/components/TimeZoneCombobox";
import { US_TIME_ZONES } from "@/shared/lib/timeZones";
import { PvSourceFields } from "./PvSourceFields";
import { DataPreview } from "./DataPreview";
import { BatteryExplainer, GridLimitsExplainer, LoadExplainer, PvExplainer, SizesExplainer } from "./SectionExplainers";
import { TariffPicker } from "./TariffPicker";
import type { StudyDraft } from "../lib/draft";

interface Props {
  draft: StudyDraft;
  onChange: (patch: Partial<StudyDraft>) => void;
}

const US_ZONES = { region: "United States", zones: US_TIME_ZONES };

type NumberField = {
  [Key in keyof StudyDraft]: StudyDraft[Key] extends string ? Key : never;
}[keyof StudyDraft];

/** A study as the user enters it: the load is required, everything else optional (PV, grid
 * limits, tariff, battery costs). Each one given adds to the results. */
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
          <div className="space-y-1">
            <Label htmlFor="sizing-timezone" className="text-xs text-muted-foreground">Billing time zone</Label>
            <TimeZoneCombobox
              id="sizing-timezone"
              value={draft.timezone}
              onChange={timezone => onChange({ timezone })}
              emptyLabel="The historian site's zone (else UTC)"
              only={US_ZONES}
              className="h-8 text-sm"
            />
          </div>
        </div>
      </Section>

      <Section
        title="Load profile"
        description={draft.pvKind === "none"
          ? "The site's net grid import (required). A full year is best."
          : "The site's consumption before PV (required). A full year is best."}
        how={<LoadExplainer />}
        data={<DataPreview draft={draft} />}
      >
        <LoadSourceFields draft={draft} onChange={onChange} />
      </Section>

      <Section
        title="PV"
        description="Optional. The site's PV generation, on the load's dates."
        how={<PvExplainer />}
        data={draft.pvKind === "none" ? undefined : <DataPreview draft={draft} />}
      >
        <PvSourceFields draft={draft} onChange={onChange} />
      </Section>

      <Section
        title="Grid limits"
        description="Optional. What the grid connection allows: the run recommends the smallest size that keeps within them. Empty: no limit."
        how={<GridLimitsExplainer />}
      >
        <div className="grid gap-3 sm:grid-cols-3">
          {field("importLimitKw", "Import limit, kW", "e.g. 500")}
          {field("exportLimitKw", "Export limit, kW", "0 = no export")}
          {field("allowedCurtailmentPct", "PV that may be wasted, %")}
        </div>
      </Section>

      <Section title="Tariff" description="Optional. The utility rate the site is billed on: adds the bill and savings to the results.">
        <TariffPicker
          tariffId={draft.tariffId}
          version={draft.tariffVersion}
          onChange={(tariffId, tariffVersion) => onChange({ tariffId, tariffVersion })}
        />
      </Section>

      <Section
        title="Battery"
        description="Performance starts at common defaults. Costs are optional: with them the results add capex, NPV and payback."
        how={<BatteryExplainer />}
      >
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

      <Section title="Finance" description="Used only for NPV and payback (with costs and a tariff).">
        <div className="grid gap-3 sm:grid-cols-3">
          {field("lifetimeYears", "Lifetime (years)")}
          {field("discountRatePct", "Discount rate %")}
        </div>
      </Section>

      <Section
        title="Sizes to compare"
        description="Every power × energy pair is tried. For a battery you already have, enter its one size. Empty: suggested from what the grid limits need (or the peak)."
        how={<SizesExplainer />}
      >
        <div className="grid gap-3 sm:grid-cols-2">
          {field("powersKw", "Power, kW", "e.g. 100, 200, 300")}
          {field("energiesKwh", "Energy, kWh", "e.g. 200, 400, 800")}
        </div>
      </Section>
    </div>
  );
}

/** A form section: a one-line explanation, and on demand a diagram of how the input is used
 * (example data) and the user's own data (the preview). */
export function Section({ title, description, how, data, children }: {
  title: string;
  description?: string;
  how?: ReactNode;
  data?: ReactNode;
  children: ReactNode;
}) {
  const [open, setOpen] = useState<"how" | "data" | null>(null);
  const toggle = (panel: "how" | "data") => setOpen(current => (current === panel ? null : panel));
  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="space-y-1.5">
            <CardTitle className="text-base">{title}</CardTitle>
            {description && <CardDescription>{description}</CardDescription>}
          </div>
          {(how || data) && (
            <div className="flex gap-1">
              {how && (
                <Button type="button" size="sm" variant={open === "how" ? "secondary" : "ghost"} className="h-7 text-xs" aria-expanded={open === "how"} onClick={() => toggle("how")}>
                  <HelpCircle aria-hidden className="mr-1 h-3.5 w-3.5" />{open === "how" ? "Hide how" : "Show how"}
                </Button>
              )}
              {data && (
                <Button type="button" size="sm" variant={open === "data" ? "secondary" : "ghost"} className="h-7 text-xs" aria-expanded={open === "data"} onClick={() => toggle("data")}>
                  <BarChart3 aria-hidden className="mr-1 h-3.5 w-3.5" />{open === "data" ? "Hide my data" : "Show my data"}
                </Button>
              )}
            </div>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {open === "how" && how}
        {open === "data" && data}
        {children}
      </CardContent>
    </Card>
  );
}
