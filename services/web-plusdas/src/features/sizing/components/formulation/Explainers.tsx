import { useRef, useState, type PointerEvent, type ReactNode } from "react";
import { CircleHelp } from "lucide-react";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { CHART_COLORS } from "@/shared/lib/chartPalette";
import { cn } from "@/lib/utils";

// The formulation page's explanations for an engineer who isn't an optimization specialist:
// each opens on hover (a mouse) or a tap (a touch screen), with a small diagram and a few lines.

// How long the pointer may leave the trigger before the card closes (time to move into it).
const CLOSE_DELAY_MS = 150;

/** A help card on a trigger: the default trigger is a "?" icon; `trigger` wraps any element. */
export function HoverExplain({ label, title, trigger, children, className }: {
  label: string;
  title: string;
  trigger?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  const [open, setOpen] = useState(false);
  const closeTimer = useRef<number | null>(null);
  const cancelClose = () => {
    if (closeTimer.current !== null) window.clearTimeout(closeTimer.current);
    closeTimer.current = null;
  };
  const openNow = (event: PointerEvent) => {
    if (event.pointerType !== "mouse") return;
    cancelClose();
    setOpen(true);
  };
  const closeSoon = (event: PointerEvent) => {
    if (event.pointerType !== "mouse") return;
    cancelClose();
    closeTimer.current = window.setTimeout(() => setOpen(false), CLOSE_DELAY_MS);
  };

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild onPointerEnter={openNow} onPointerLeave={closeSoon}>
        {trigger ?? (
          <button type="button" aria-label={label} className="inline-flex h-5 w-5 items-center justify-center rounded-full text-muted-foreground hover:text-foreground">
            <CircleHelp aria-hidden className="h-4 w-4" />
          </button>
        )}
      </PopoverTrigger>
      <PopoverContent
        align="start"
        className={cn("w-[30rem] max-w-[calc(100vw-2rem)] space-y-3 p-4", className)}
        onPointerEnter={openNow}
        onPointerLeave={closeSoon}
      >
        <p className="text-sm font-medium">{title}</p>
        {children}
      </PopoverContent>
    </Popover>
  );
}

function Caption({ children }: { children: ReactNode }) {
  return <div className="space-y-1.5 text-xs text-muted-foreground">{children}</div>;
}

function Figure({ children, caption }: { children: ReactNode; caption: string }) {
  return (
    <figure className="space-y-1">
      {children}
      <figcaption className="text-center text-[11px] text-muted-foreground">{caption}</figcaption>
    </figure>
  );
}

// --- Convexity: one valley vs several ---------------------------------------------------------

const CURVE_WIDTH = 200;
const CURVE_HEIGHT = 110;

function curvePath(costAt: (position: number) => number): string {
  const points: string[] = [];
  for (let step = 0; step <= 100; step += 1) {
    const position = step / 100;
    points.push(`${(10 + position * (CURVE_WIDTH - 20)).toFixed(1)},${costAt(position).toFixed(1)}`);
  }
  return `M ${points.join(" L ")}`;
}

// Screen y of the cost (larger y is lower on screen, so a lower cost sits deeper).
const bowl = (position: number) => 18 + 80 * (1 - ((position - 0.5) / 0.5) ** 2);
const bump = (position: number, centre: number, width: number) => Math.exp(-(((position - centre) / width) ** 2));
const hills = (position: number) => 22 + 40 * bump(position, 0.28, 0.1) + 74 * bump(position, 0.72, 0.11);

function Ball({ x, y, color, label, anchor = "middle" }: { x: number; y: number; color: string; label: string; anchor?: "start" | "middle" | "end" }) {
  return (
    <g>
      <circle cx={x} cy={y - 5} r={5} fill={color} />
      <text x={x} y={y + 12} fontSize={9} textAnchor={anchor} fill="currentColor">{label}</text>
    </g>
  );
}

function landscapeX(position: number) {
  return 10 + position * (CURVE_WIDTH - 20);
}

export function ConvexityDiagram() {
  return (
    <div className="grid grid-cols-2 gap-3">
      <Figure caption="Convex (an LP): one valley">
        <svg viewBox={`0 0 ${CURVE_WIDTH} ${CURVE_HEIGHT + 16}`} className="w-full text-foreground" role="img" aria-label="A bowl-shaped cost with one minimum">
          <path d={curvePath(bowl)} fill="none" stroke={CHART_COLORS.blue} strokeWidth={2} />
          <Ball x={landscapeX(0.5)} y={bowl(0.5)} color={CHART_COLORS.emerald} label="the minimum" />
        </svg>
      </Figure>
      <Figure caption="Not convex: several valleys">
        <svg viewBox={`0 0 ${CURVE_WIDTH} ${CURVE_HEIGHT + 16}`} className="w-full text-foreground" role="img" aria-label="A wavy cost with a local and a global minimum">
          <path d={curvePath(hills)} fill="none" stroke={CHART_COLORS.blue} strokeWidth={2} />
          <Ball x={landscapeX(0.28)} y={hills(0.28)} color={CHART_COLORS.amber} label="stuck: local" />
          <Ball x={landscapeX(0.72)} y={hills(0.72)} color={CHART_COLORS.emerald} label="global" />
        </svg>
      </Figure>
    </div>
  );
}

// --- Duality gap: the lower bound meets the schedule found ---------------------------------------

export function DualityGapDiagram() {
  const bound = 90;
  const others = [112, 128, 141, 150, 163, 176, 188, 199];
  return (
    <Figure caption="Every dot is a schedule that meets the constraints, placed by its cost">
      <svg viewBox="0 0 220 74" className="w-full text-foreground" role="img" aria-label="The schedule found sits on the lower bound">
        <rect x={10} y={14} width={bound - 10} height={30} fill={CHART_COLORS.red} fillOpacity={0.12} />
        <text x={(bound + 10) / 2} y={33} fontSize={8} textAnchor="middle" fill="currentColor">impossible</text>
        <line x1={10} y1={44} x2={212} y2={44} stroke="currentColor" strokeOpacity={0.5} />
        <text x={212} y={56} fontSize={8} textAnchor="end" fill="currentColor">cost →</text>
        {others.map(x => <circle key={x} cx={x} cy={34} r={3.5} fill="currentColor" fillOpacity={0.35} />)}
        <line x1={bound} y1={8} x2={bound} y2={50} stroke={CHART_COLORS.red} strokeWidth={2} strokeDasharray="4 2" />
        <text x={bound} y={64} fontSize={8} textAnchor="middle" fill={CHART_COLORS.red}>lower bound (dual)</text>
        <circle cx={bound} cy={34} r={5} fill={CHART_COLORS.emerald} />
        <text x={bound + 7} y={12} fontSize={8} fill={CHART_COLORS.emerald}>schedule found</text>
      </svg>
    </Figure>
  );
}

// --- Charge and discharge at once ------------------------------------------------------------

function BatteryBox({ x, label }: { x: number; label: string }) {
  return (
    <g>
      <rect x={x} y={22} width={44} height={30} rx={4} fill="none" stroke="currentColor" strokeWidth={1.5} />
      <rect x={x + 44} y={31} width={4} height={12} fill="currentColor" />
      <text x={x + 22} y={41} fontSize={9} textAnchor="middle" fill="currentColor">{label}</text>
    </g>
  );
}

function Arrow({ x1, x2, y, color, label }: { x1: number; x2: number; y: number; color: string; label: string }) {
  const head = x2 > x1 ? -5 : 5;
  return (
    <g>
      <line x1={x1} y1={y} x2={x2} y2={y} stroke={color} strokeWidth={2} />
      <path d={`M ${x2} ${y} l ${head} -3 l 0 6 z`} fill={color} />
      <text x={(x1 + x2) / 2} y={y - 4} fontSize={8} textAnchor="middle" fill={color}>{label}</text>
    </g>
  );
}

export function SimultaneousDiagram() {
  return (
    <div className="grid grid-cols-2 gap-3">
      <Figure caption="What a pure LP may do in one slot">
        <svg viewBox="0 0 120 70" className="w-full text-foreground" role="img" aria-label="Charging 20 kW and discharging 5 kW in the same slot">
          <Arrow x1={4} x2={36} y={18} color={CHART_COLORS.emerald} label="charge 20" />
          <Arrow x1={36} x2={4} y={58} color={CHART_COLORS.red} label="discharge 5" />
          <BatteryBox x={40} label="BESS" />
          <text x={100} y={40} fontSize={8} textAnchor="middle" fill="currentColor">net +15</text>
        </svg>
      </Figure>
      <Figure caption="What a real battery does">
        <svg viewBox="0 0 120 70" className="w-full text-foreground" role="img" aria-label="Charging 15 kW only">
          <Arrow x1={4} x2={36} y={18} color={CHART_COLORS.emerald} label="charge 15" />
          <BatteryBox x={40} label="BESS" />
          <text x={100} y={40} fontSize={8} textAnchor="middle" fill="currentColor">one way</text>
        </svg>
      </Figure>
    </div>
  );
}

// --- Re-plans: a rolling horizon -------------------------------------------------------------

export function ReplanDiagram({ horizonHours, resolveMinutes }: { horizonHours: number; resolveMinutes: number }) {
  const rows = [0, 1, 2];
  const step = 26; // px per re-plan interval
  const horizonWidth = 150;
  return (
    <Figure caption={`Each re-plan plans ${horizonHours} h ahead; only its first ${resolveMinutes} min is carried out`}>
      <svg viewBox="0 0 240 92" className="w-full text-foreground" role="img" aria-label="Three re-plans, each shifted by one interval">
        {rows.map(row => {
          const x = 46 + row * step;
          const y = 10 + row * 24;
          return (
            <g key={row}>
              <text x={4} y={y + 10} fontSize={8} fill="currentColor">#{row + 1}</text>
              <rect x={x} y={y} width={horizonWidth} height={14} fill={CHART_COLORS.blue} fillOpacity={0.15} stroke={CHART_COLORS.blue} strokeDasharray="3 2" />
              <rect x={x} y={y} width={step} height={14} fill={CHART_COLORS.emerald} />
              {row === 0 && <text x={x + step + 4} y={y + 10} fontSize={8} fill="currentColor">planned, then replaced</text>}
            </g>
          );
        })}
        <text x={46} y={86} fontSize={8} fill={CHART_COLORS.emerald}>■ carried out</text>
        <text x={120} y={86} fontSize={8} fill="currentColor">time →</text>
      </svg>
    </Figure>
  );
}

// --- The explanations themselves ---------------------------------------------------------------

export function ProofExplanation() {
  return (
    <>
      <ConvexityDiagram />
      <Caption>
        <p>Picture the cost of every possible schedule as a landscape: the solver looks for its lowest point.</p>
        <p><span className="font-medium text-foreground">Local minimum:</span> a point lower than everything right around it, a valley. <span className="font-medium text-foreground">Global minimum:</span> the lowest point of the whole landscape.</p>
        <p>With several valleys (right), a search can stop in one that isn't the deepest. This problem is a linear program: costs and limits are all straight-line sums, so its landscape is <span className="font-medium text-foreground">convex</span>, a single valley (left). Every local minimum is then the global one; there is nowhere to get stuck.</p>
      </Caption>
    </>
  );
}

export function ProvenExplanation({ horizonHours }: { horizonHours: number }) {
  return (
    <>
      <DualityGapDiagram />
      <Caption>
        <p>Next to the schedule, the solver computes a <span className="font-medium text-foreground">lower bound</span> (the dual): a cost no schedule meeting the constraints can go below, worked out from the constraints themselves.</p>
        <p>When the schedule found costs the same as the bound (a <span className="font-medium text-foreground">duality gap</span> of 0), nothing cheaper can exist: that is the proof. The two other checks confirm the schedule really meets every constraint and that no allowed change would still lower the cost.</p>
        <p>"Global" means for this re-plan: its {horizonHours} h and the forecast it saw. Over a month, the backtest's perfect hindsight run shows how far the re-plans fall short of the best possible month.</p>
      </Caption>
    </>
  );
}

export function SimultaneousExplanation() {
  return (
    <>
      <SimultaneousDiagram />
      <Caption>
        <p>The LP gives each battery a charge and a discharge power in every slot, and nothing (no on/off switch) stops both from being above zero at once. A real battery can't do that.</p>
        <p>Usually the LP never does it: every kWh through the battery loses some to efficiency, so charging and discharging at once only wastes energy. It could happen only when wasting energy pays, a negative price for one.</p>
        <p>"No charge and discharge at once" means this solve never did it, so the LP's answer is one a real battery can carry out exactly. If it does happen, the page lists the slots, and the site sees only the net power.</p>
      </Caption>
    </>
  );
}

export function ReplanExplanation({ horizonHours, resolveMinutes, solveCount }: { horizonHours: number; resolveMinutes: number; solveCount: number }) {
  return (
    <>
      <ReplanDiagram horizonHours={horizonHours} resolveMinutes={resolveMinutes} />
      <Caption>
        <p>On site, the EMS doesn't plan once. Every {resolveMinutes} min it solves a fresh plan for the next {horizonHours} h with the latest battery charge and forecast, carries out only the first {resolveMinutes} min, then plans again. This is a rolling horizon (model predictive control).</p>
        <p>This run made {solveCount} re-plans. Pick one to see the exact problem it solved: the charge it started from, this month's peaks so far, and the forecast it saw then.</p>
      </Caption>
    </>
  );
}

export function ObjectiveExplanation() {
  return (
    <Caption>
      <p>The objective is the one number the solver makes as small as it can: what the site pays over the horizon, in $.</p>
      <p>It is a sum of terms. Costs push it up (energy bought, demand charges, battery wear); credits push it down (energy sold, energy left in the battery at the end). The waterfall shows each term moving the total, from $0 to the result.</p>
      <p>The tie-breaks are tiny costs that only choose between schedules that would otherwise cost exactly the same.</p>
    </Caption>
  );
}
