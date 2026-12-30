import { Link } from "react-router-dom";
import { BatteryCharging, Play } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

const TOOLS: { path: string; title: string; description: string; icon: LucideIcon }[] = [
  {
    path: "/optimizer/sizing",
    title: "Sizing tool",
    description: "Size a battery for a site: try sizes on a year of load, PV and the tariff, with the money if you give costs.",
    icon: BatteryCharging,
  },
  {
    path: "/optimizer/run",
    title: "Run optimization",
    description:
      "Replay a battery on real or estimated data with the EMS optimizer re-planning as it would on site, and see the bill against no battery and perfect hindsight.",
    icon: Play,
  },
];

/** The optimizer's landing page: its two tools. */
export default function OptimizerHomePage() {
  return (
    <div className="space-y-6 p-4 md:p-6">
      <header>
        <h1 className="text-2xl font-semibold">Optimizer</h1>
        <p className="text-sm text-muted-foreground">Plan a site's battery: how big, and how the EMS would run it.</p>
      </header>
      <div className="grid gap-4 md:grid-cols-2">
        {TOOLS.map(tool => (
          <Link key={tool.path} to={tool.path} className="rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
            <Card className="h-full transition-colors hover:border-primary hover:bg-muted/40">
              <CardHeader>
                <tool.icon aria-hidden className="mb-2 h-6 w-6 text-primary" />
                <CardTitle className="text-lg">{tool.title}</CardTitle>
                <CardDescription>{tool.description}</CardDescription>
              </CardHeader>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  );
}
