import type { DashboardPanel } from "@/api/types/siteDashboards";
import { AlarmsPanelView } from "./AlarmsPanelView";
import { GaugePanelView } from "./GaugePanelView";
import { LatestTablePanelView } from "./LatestTablePanelView";
import { PanelMessage } from "./PanelMessage";
import { StatPanelView } from "./StatPanelView";
import { TextPanelView } from "./TextPanelView";
import { TimeseriesPanelView } from "./TimeseriesPanelView";

// A panel's content, by its type.
export function PanelView({ panel }: { panel: DashboardPanel }) {
  if ("targets" in panel && panel.targets.length === 0) return <PanelMessage>Edit the panel to pick its data.</PanelMessage>;
  switch (panel.type) {
    case "timeseries": return <TimeseriesPanelView panel={panel} />;
    case "stat": return <StatPanelView panel={panel} />;
    case "gauge": return <GaugePanelView panel={panel} />;
    case "latest_table": return <LatestTablePanelView panel={panel} />;
    case "alarms": return <AlarmsPanelView panel={panel} />;
    case "text": return <TextPanelView panel={panel} />;
  }
}
