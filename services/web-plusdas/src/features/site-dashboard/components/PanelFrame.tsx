import type { ReactNode } from "react";
import { AlertTriangle, Copy, GripVertical, Pencil, Trash2 } from "lucide-react";
import type { DashboardPanel } from "@/api/types/siteDashboards";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";

// The class react-grid-layout drags a panel by (its title bar, in edit mode only).
export const DRAG_HANDLE_CLASS = "dashboard-panel-drag";

interface PanelFrameProps {
  panel: DashboardPanel;
  /** What no longer fits the site (e.g. a deleted point), from backend-ot. */
  problems: string[];
  editing: boolean;
  onEdit?: () => void;
  onDuplicate?: () => void;
  onDelete?: () => void;
  children: ReactNode;
}

// A panel's card: its title bar (with the edit tools in edit mode) and its content.
export function PanelFrame({ panel, problems, editing, onEdit, onDuplicate, onDelete, children }: PanelFrameProps) {
  const showHeader = editing || !!panel.title || problems.length > 0;
  return (
    <div className={cn("flex h-full flex-col overflow-hidden rounded-lg border bg-card text-card-foreground shadow-sm",
      editing && "ring-1 ring-primary/30")}>
      {showHeader && (
        <div className={cn("flex min-h-8 items-center gap-1 border-b px-2", editing && `${DRAG_HANDLE_CLASS} cursor-move`)}>
          {editing && <GripVertical aria-hidden className="h-4 w-4 shrink-0 text-muted-foreground" />}
          <h3 className="min-w-0 flex-1 truncate text-sm font-medium" title={panel.title || undefined}>{panel.title}</h3>
          {problems.length > 0 && (
            <Tooltip>
              <TooltipTrigger asChild>
                <span className="text-warning" aria-label="This panel has problems">
                  <AlertTriangle className="h-4 w-4" />
                </span>
              </TooltipTrigger>
              <TooltipContent className="max-w-xs">
                <ul className="list-disc space-y-0.5 pl-4 text-xs">
                  {problems.map(problem => <li key={problem}>{problem}</li>)}
                </ul>
              </TooltipContent>
            </Tooltip>
          )}
          {editing && (
            // Not a drag handle: a click on a tool must not start a drag.
            <div className="flex shrink-0 items-center" onMouseDown={event => event.stopPropagation()} onTouchStart={event => event.stopPropagation()}>
              <Button variant="ghost" size="icon" className="h-7 w-7" onClick={onEdit} aria-label={`Edit ${panel.title || "panel"}`}>
                <Pencil className="h-3.5 w-3.5" />
              </Button>
              <Button variant="ghost" size="icon" className="h-7 w-7" onClick={onDuplicate} aria-label={`Duplicate ${panel.title || "panel"}`}>
                <Copy className="h-3.5 w-3.5" />
              </Button>
              <Button variant="ghost" size="icon" className="h-7 w-7 text-destructive" onClick={onDelete} aria-label={`Remove ${panel.title || "panel"}`}>
                <Trash2 className="h-3.5 w-3.5" />
              </Button>
            </div>
          )}
        </div>
      )}
      <div className="min-h-0 flex-1 p-2">{children}</div>
    </div>
  );
}
