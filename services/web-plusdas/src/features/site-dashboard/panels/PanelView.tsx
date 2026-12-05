import type { DashboardPanel } from "@/api/types/siteDashboards";
import { AlarmsPanelView } from "./AlarmsPanelView";
import { BarGaugePanelView } from "./BarGaugePanelView";
import { DataFreshnessPanelView } from "./DataFreshnessPanelView";
import { GaugePanelView } from "./GaugePanelView";
import { HeatmapPanelView } from "./HeatmapPanelView";
import { HistogramPanelView } from "./HistogramPanelView";
import { LatestTablePanelView } from "./LatestTablePanelView";
import { PanelMessage } from "./PanelMessage";
import { StatPanelView } from "./StatPanelView";
import { StateTimelinePanelView } from "./StateTimelinePanelView";
import { TablePanelView } from "./TablePanelView";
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
    case "heatmap": return <HeatmapPanelView panel={panel} />;
    case "bar_gauge": return <BarGaugePanelView panel={panel} />;
    case "state_timeline": return <StateTimelinePanelView panel={panel} />;
    case "table": return <TablePanelView panel={panel} />;
    case "histogram": return <HistogramPanelView panel={panel} />;
    case "data_freshness": return <DataFreshnessPanelView panel={panel} />;
  }
}
