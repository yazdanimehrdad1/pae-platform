import { useState, type DragEvent, type ReactNode } from "react";
import { Pencil, PanelLeftOpen, Plus, Trash2, TrendingUp, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import type { Trend } from "../types";
import { MAX_TRENDS } from "../hooks/useTrendCollection";

// How many charts the layout shows at once: up to one per trend.
const LAYOUT_COUNTS = Array.from({ length: MAX_TRENDS }, (_, index) => index + 1);

// Above the charts: a tab per trend (drag to reorder; clear, rename, delete), the current trend,
// the layout (how many charts) and New Trend.
export function TrendTabsBar({
  trends, currentTrendId, onSelectTrend, onCurrentTrendChange, onMoveTrend, onClearTrend, onRenameTrend, onDeleteTrend,
  layoutCount, onLayoutCountChange, onNewTrend, onOpenPanel,
}: {
  trends: Trend[];
  currentTrendId: string;
  /** A trend tab was clicked: make it current and scroll to its chart. */
  onSelectTrend: (trendId: string) => void;
  /** The trend picker: make it current only. */
  onCurrentTrendChange: (trendId: string) => void;
  onMoveTrend: (draggedTrendId: string, targetTrendId: string) => void;
  onClearTrend: (trendId: string) => void;
  onRenameTrend: (trendId: string) => void;
  onDeleteTrend: (trendId: string) => void;
  layoutCount: number;
  onLayoutCountChange: (count: number) => void;
  onNewTrend: () => void;
  /** Below laptop width: opens the Trends panel drawer (undefined hides the button). */
  onOpenPanel?: () => void;
}) {
  const [draggedTrendId, setDraggedTrendId] = useState<string | null>(null);

  const handleDragStart = (event: DragEvent, trendId: string) => {
    setDraggedTrendId(trendId);
    event.dataTransfer.effectAllowed = 'move';
    if (event.currentTarget instanceof HTMLElement) event.currentTarget.style.opacity = '0.5';
  };
  const handleDragEnd = (event: DragEvent) => {
    if (event.currentTarget instanceof HTMLElement) event.currentTarget.style.opacity = '1';
    setDraggedTrendId(null);
  };
  const handleDrop = (event: DragEvent, targetTrendId: string) => {
    event.preventDefault();
    if (!draggedTrendId || draggedTrendId === targetTrendId) return;
    onMoveTrend(draggedTrendId, targetTrendId);
    setDraggedTrendId(null);
  };

  return (
    <div className="border-b border-border px-4 py-3 md:px-6 md:py-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        {onOpenPanel && (
          <Button variant="outline" size="sm" className="gap-2" onClick={onOpenPanel}>
            <PanelLeftOpen className="w-4 h-4" />Trends Panel
          </Button>
        )}
        <div className="flex items-center gap-2 min-w-0 basis-full overflow-x-auto xl:basis-auto xl:flex-1">
          {trends.map(trend => {
            const isCurrent = currentTrendId === trend.id;
            const actions: { icon: ReactNode; onClick: () => void; disabled: boolean; tooltip: string }[] = [
              { icon: <X className="w-3 h-3" />, onClick: () => onClearTrend(trend.id), disabled: trend.points.length === 0, tooltip: "Clear all points" },
              { icon: <Pencil className="w-3 h-3" />, onClick: () => onRenameTrend(trend.id), disabled: false, tooltip: "Edit trend name" },
              { icon: <Trash2 className="w-3 h-3" />, onClick: () => onDeleteTrend(trend.id), disabled: false, tooltip: "Delete trend" },
            ];
            return (
              <div key={trend.id} draggable onDragStart={(event) => handleDragStart(event, trend.id)} onDragEnd={handleDragEnd} onDragOver={(event) => { event.preventDefault(); event.dataTransfer.dropEffect = 'move'; }} onDrop={(event) => handleDrop(event, trend.id)}
                className={`flex items-center gap-1 rounded-md border cursor-move transition-opacity ${isCurrent ? "bg-primary text-primary-foreground border-primary" : "bg-background border-border"} ${draggedTrendId === trend.id ? "opacity-50" : ""}`}>
                <Button variant="ghost" size="sm" onClick={() => onSelectTrend(trend.id)}
                  className={`flex items-center gap-2 whitespace-nowrap h-8 ${isCurrent ? "text-primary-foreground hover:bg-primary/90" : "hover:bg-muted"}`}>
                  <TrendingUp className="w-4 h-4" />{trend.name}
                </Button>
                <div className="flex items-center pr-1">
                  {actions.map((action, actionIndex) => (
                    <TooltipProvider key={actionIndex}>
                      <Tooltip>
                        <TooltipTrigger asChild>
                          <Button variant="ghost" size="icon" className={`h-6 w-6 ${isCurrent ? "text-primary-foreground hover:bg-primary/80" : "hover:bg-muted"}`}
                            onClick={(event) => { event.stopPropagation(); action.onClick(); }} disabled={action.disabled}>
                            {action.icon}
                          </Button>
                        </TooltipTrigger>
                        <TooltipContent><p>{action.tooltip}</p></TooltipContent>
                      </Tooltip>
                    </TooltipProvider>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Select value={currentTrendId} onValueChange={onCurrentTrendChange}>
            <SelectTrigger className="hidden sm:flex sm:w-[200px]"><SelectValue placeholder="Select a trend" /></SelectTrigger>
            <SelectContent>{trends.map(trend => <SelectItem key={trend.id} value={trend.id}>{trend.name}</SelectItem>)}</SelectContent>
          </Select>
          <div className="flex items-center gap-2">
            <Label htmlFor="layout-count">Layout</Label>
            <Select value={layoutCount.toString()} onValueChange={(value) => onLayoutCountChange(Number(value))}>
              <SelectTrigger className="w-[120px]" id="layout-count"><SelectValue /></SelectTrigger>
              <SelectContent>
                {LAYOUT_COUNTS.map(count => <SelectItem key={count} value={count.toString()}>{count} Trend{count > 1 ? 's' : ''}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <span>
                  <Button size="sm" onClick={onNewTrend} className="gap-2" disabled={trends.length >= MAX_TRENDS}>
                    <Plus className="w-4 h-4" />New Trend
                  </Button>
                </span>
              </TooltipTrigger>
              {trends.length >= MAX_TRENDS && <TooltipContent><p>Maximum of {MAX_TRENDS} trends reached.</p></TooltipContent>}
            </Tooltip>
          </TooltipProvider>
        </div>
      </div>
    </div>
  );
}
