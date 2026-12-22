import type { ReactNode } from "react";
import { Area, CartesianGrid, ComposedChart, Legend, Line, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { CHART_COLORS } from "@/shared/lib/chartPalette";
import { cn } from "@/lib/utils";
import { EXAMPLE_BATTERY, EXAMPLE_EXPORT_LIMIT_KW, EXAMPLE_IMPORT_LIMIT_KW, exampleDay, exampleNeed, exampleSizes } from "../lib/examples";

// The "Show how" diagrams of the study form: the same made-up site every time (lib/examples.ts),
// so they explain the input, not the study's data.

const day = exampleDay();

function Explainer({ children, caption }: { children: ReactNode; caption: ReactNode }) {
  return (
    <div className="space-y-2 rounded-md border bg-muted/30 p-3">
      <p className="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">Example site, one day</p>
      {children}
      <div className="space-y-1 text-xs text-muted-foreground">{caption}</div>
    </div>
  );
}

function DayChart({ children }: { children: ReactNode }) {
  return (
    <div className="h-48">
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={day} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" className="stroke-muted" />
          <XAxis dataKey="hour" fontSize={10} minTickGap={24} />
          <YAxis fontSize={10} width={52} unit=" kW" />
          <Tooltip />
          <Legend wrapperStyle={{ fontSize: 11 }} />
          {children}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}

export function LoadExplainer() {
  return (
    <Explainer caption={<>
      <p>The load profile is the site's power use every 15 minutes, ideally for a whole year. The battery has to serve its hardest moments, so the sizing looks at the peaks and how long they last, not at the average.</p>
      <p>From the historian: the site's meter points. Typical profile: a made-up year shaped like the load type, between the min and max you give.</p>
    </>}>
      <DayChart>
        <Line type="monotone" dataKey="load" name="Load" stroke={CHART_COLORS.blue} dot={false} isAnimationActive={false} />
      </DayChart>
    </Explainer>
  );
}

export function PvExplainer() {
  return (
    <Explainer caption={<>
      <p>PV covers the load first. What is left (grid) is what the site imports; below zero, PV is larger than the load and the surplus is exported, or stored by the battery.</p>
      <p>With PV, the load profile must be the site's use before PV, so the run can subtract it.</p>
    </>}>
      <DayChart>
        <Line type="monotone" dataKey="load" name="Load" stroke={CHART_COLORS.blue} dot={false} isAnimationActive={false} />
        <Line type="monotone" dataKey="pv" name="PV" stroke={CHART_COLORS.amber} dot={false} isAnimationActive={false} />
        <Line type="monotone" dataKey="grid" name="Grid (load − PV)" stroke={CHART_COLORS.emerald} strokeWidth={2} dot={false} isAnimationActive={false} />
        <ReferenceLine y={0} stroke="currentColor" strokeOpacity={0.3} />
      </DayChart>
    </Explainer>
  );
}

export function GridLimitsExplainer() {
  const need = exampleNeed();
  return (
    <Explainer caption={<>
      <p><span className="font-medium text-red-600">Red</span>: import above the {EXAMPLE_IMPORT_LIMIT_KW} kW limit ({need.importKw} kW at most, {need.importKwh} kWh that day). The battery must supply it: its power must reach the highest kW, its energy must last the whole stretch.</p>
      <p><span className="font-medium text-amber-600">Amber</span>: PV above the {EXAMPLE_EXPORT_LIMIT_KW} kW export limit ({need.exportKw} kW at most, {need.exportKwh} kWh). The battery must store it, or it is wasted (curtailed).</p>
      <p>"PV that may be wasted" allows some of the amber to be lost. A size meets the limits when it never imports over the limit and wastes no more than that all year.</p>
    </>}>
      <DayChart>
        <Area type="monotone" dataKey="overImport" name="Over the import limit" stroke="none" fill={CHART_COLORS.red} fillOpacity={0.35} isAnimationActive={false} />
        <Area type="monotone" dataKey="overExport" name="Over the export limit" stroke="none" fill={CHART_COLORS.amber} fillOpacity={0.45} isAnimationActive={false} />
        <Line type="monotone" dataKey="grid" name="Grid (load − PV)" stroke={CHART_COLORS.emerald} strokeWidth={2} dot={false} isAnimationActive={false} />
        <ReferenceLine y={EXAMPLE_IMPORT_LIMIT_KW} stroke={CHART_COLORS.red} strokeDasharray="6 4" label={{ value: "Import limit", fontSize: 10, position: "insideTopLeft" }} />
        <ReferenceLine y={-EXAMPLE_EXPORT_LIMIT_KW} stroke={CHART_COLORS.orange} strokeDasharray="6 4" label={{ value: "Export limit", fontSize: 10, position: "insideBottomLeft" }} />
      </DayChart>
    </Explainer>
  );
}

export function BatteryExplainer() {
  const { energyKwh, minSocPct, maxSocPct, roundTripPct } = EXAMPLE_BATTERY;
  const usable = (energyKwh * (maxSocPct - minSocPct)) / 100;
  const back = (usable * roundTripPct) / 100;
  return (
    <div className="space-y-2 rounded-md border bg-muted/30 p-3">
      <p className="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">Example battery, {energyKwh} kWh</p>
      <div className="flex h-8 overflow-hidden rounded border text-[10px]">
        <div className="flex items-center justify-center bg-muted text-muted-foreground" style={{ width: `${minSocPct}%` }}>{minSocPct}%</div>
        <div className="flex flex-1 items-center justify-center bg-emerald-500/30 font-medium">Usable: {usable} kWh ({minSocPct}–{maxSocPct}%)</div>
        <div className="flex items-center justify-center bg-muted text-muted-foreground" style={{ width: `${100 - maxSocPct}%` }} />
      </div>
      <div className="space-y-1 text-xs text-muted-foreground">
        <p><span className="font-medium text-foreground">Energy (kWh)</span> is how much it holds; <span className="font-medium text-foreground">power (kW)</span> is how fast it charges and discharges. A size is a pair: 100 kW / 200 kWh runs 2 hours at full power.</p>
        <p>Min and max SOC keep the cells healthy, so only the green part is used. Round-trip efficiency is what comes back: {roundTripPct}% here, so a full charge of {usable} kWh gives back about {back.toFixed(0)} kWh.</p>
        <p>Costs are optional: with them the results add capex, NPV and payback.</p>
      </div>
    </div>
  );
}

export function SizesExplainer() {
  const sizes = exampleSizes();
  const powers = [...new Set(sizes.map(size => size.powerKw))];
  const energies = [...new Set(sizes.map(size => size.energyKwh))];
  const need = exampleNeed();
  return (
    <div className="space-y-2 rounded-md border bg-muted/30 p-3">
      <p className="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">Example: the red stretch above, {need.importKw} kW and {need.importKwh} kWh</p>
      <div className="overflow-x-auto">
        <table className="text-xs">
          <thead>
            <tr>
              <th className="p-1 text-left font-normal text-muted-foreground">Power \ Energy</th>
              {energies.map(energy => <th key={energy} className="p-1 font-medium">{energy} kWh</th>)}
            </tr>
          </thead>
          <tbody>
            {powers.map(power => (
              <tr key={power}>
                <th className="p-1 text-left font-medium">{power} kW</th>
                {energies.map(energy => {
                  const size = sizes.find(item => item.powerKw === power && item.energyKwh === energy);
                  return (
                    <td key={energy} className="p-1">
                      <div className={cn("rounded px-2 py-1 text-center", size?.meets ? "bg-emerald-500/20 text-emerald-800 dark:text-emerald-300" : "bg-red-500/10 text-red-700 dark:text-red-300")}>
                        {size?.reason}
                      </div>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="space-y-1 text-xs text-muted-foreground">
        <p>Every power is tried with every energy, and each pair is simulated for the whole year. Too little power fails at the highest kW; too little energy runs out before the stretch ends.</p>
        <p>The recommended size is the smallest that meets the limits (the cheapest, when costs are given). Leave the fields empty and the run picks sizes around what the limits need.</p>
      </div>
    </div>
  );
}
