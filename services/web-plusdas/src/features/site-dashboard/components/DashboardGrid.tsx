import { useMemo, type RefObject } from "react";
import ReactGridLayout, { useContainerWidth, type Layout } from "react-grid-layout";
import "react-grid-layout/css/styles.css";
import type { DashboardPanel } from "@/api/types/siteDashboards";
import { useBreakpoint } from "@/shared/hooks/useBreakpoint";
import { applyLayout, GRID_COLUMNS, readingOrder, ROW_HEIGHT, toLayout } from "../lib/layout";
import { PanelView } from "../panels/PanelView";
import { DRAG_HANDLE_CLASS, PanelFrame } from "./PanelFrame";

const MARGIN = 12;

interface DashboardGridProps {
  panels: DashboardPanel[];
  problemsByPanel: Map<string, string[]>;
  editing: boolean;
  onPanelsChange?: (panels: DashboardPanel[]) => void;
  onEditPanel?: (panel: DashboardPanel) => void;
  onDuplicatePanel?: (panel: DashboardPanel) => void;
  onDeletePanel?: (panel: DashboardPanel) => void;
}

// The panels on the grid. In edit mode they move by their title bar and resize from the corner;
// otherwise they stay put. A phone stacks them in reading order, one per row, at their height.
export function DashboardGrid({
  panels, problemsByPanel, editing, onPanelsChange, onEditPanel, onDuplicatePanel, onDeletePanel,
}: DashboardGridProps) {
  const { width, containerRef, mounted } = useContainerWidth();
  const isPhone = useBreakpoint() === "phone";
  const layout = useMemo(() => toLayout(panels), [panels]);

  const frame = (panel: DashboardPanel) => (
    <PanelFrame
      panel={panel}
      problems={problemsByPanel.get(panel.id) ?? []}
      editing={editing}
      onEdit={() => onEditPanel?.(panel)}
      onDuplicate={() => onDuplicatePanel?.(panel)}
      onDelete={() => onDeletePanel?.(panel)}
    >
      <PanelView panel={panel} />
    </PanelFrame>
  );

  if (isPhone) {
    return (
      <div className="space-y-3">
        {readingOrder(panels).map(panel => (
          <div key={panel.id} style={{ height: Math.max(panel.grid.h * ROW_HEIGHT, 160) }}>{frame(panel)}</div>
        ))}
      </div>
    );
  }

  const handleLayoutChange = (next: Layout) => {
    if (!editing || !onPanelsChange) return;
    const moved = applyLayout(panels, next);
    if (moved !== panels) onPanelsChange(moved);
  };

  // react-grid-layout types its ref for React 19 (RefObject<T | null>); React 18 wants RefObject<T>.
  return (
    <div ref={containerRef as RefObject<HTMLDivElement>} className="w-full">
      {mounted && (
        <ReactGridLayout
          width={width}
          layout={layout}
          gridConfig={{ cols: GRID_COLUMNS, rowHeight: ROW_HEIGHT, margin: [MARGIN, MARGIN], containerPadding: [0, 0] }}
          dragConfig={{ enabled: editing, handle: `.${DRAG_HANDLE_CLASS}` }}
          resizeConfig={{ enabled: editing, handles: ["se"] }}
          onLayoutChange={handleLayoutChange}
        >
          {panels.map(panel => <div key={panel.id}>{frame(panel)}</div>)}
        </ReactGridLayout>
      )}
    </div>
  );
}
