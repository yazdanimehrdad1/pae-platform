import { Pencil, Plus, RotateCcw, Save, Trash2 } from "lucide-react";
import type { DeviceRecord } from "@/api/types/devices";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import type { ScanRangesEditor } from "../hooks/useScanRangesEditor";
import { SCAN_RANGE_KINDS, scanRangeRows } from "../lib/scanRanges";

// A Modbus device's scan ranges in the metadata card: a table, or the editor while editing.
export function ScanRangesSection({ liveDevice, editor, canEdit }: {
  liveDevice: DeviceRecord | undefined;
  editor: ScanRangesEditor;
  /** Off on phones (view only). */
  canEdit: boolean;
}) {
  const rows = scanRangeRows(liveDevice?.scan_ranges);
  return (
    <div className="mt-4">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs text-muted-foreground">Scan Ranges</span>
        <div className="flex items-center gap-2">
          {!editor.isEditing ? (
            <>
              <TooltipProvider>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <span>
                      <Button
                        variant="outline" size="sm" className="h-7 gap-1 text-xs"
                        disabled={!liveDevice?.scan_ranges_locked || editor.isResetting}
                        onClick={editor.reset}
                      >
                        <RotateCcw className="w-3 h-3" />Reset to Auto
                      </Button>
                    </span>
                  </TooltipTrigger>
                  {!liveDevice?.scan_ranges_locked && <TooltipContent><p>Already auto-computed</p></TooltipContent>}
                </Tooltip>
              </TooltipProvider>
              <Button variant="outline" size="sm" className="h-7 gap-1 text-xs" disabled={!liveDevice || !canEdit} onClick={editor.startEditing}>
                <Pencil className="w-3 h-3" />Edit Scan Ranges
              </Button>
            </>
          ) : (
            <>
              <Button variant="ghost" size="sm" className="h-7 text-xs" onClick={editor.cancelEditing}>Cancel</Button>
              <Button
                size="sm" className="h-7 gap-1 text-xs"
                disabled={!editor.isDraftValid || editor.isSaving}
                onClick={editor.save}
              >
                <Save className="w-3 h-3" />Save & Lock
              </Button>
            </>
          )}
        </div>
      </div>

      {!editor.isEditing ? (
        rows.length > 0 ? (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-xs text-muted-foreground border-b">
                <th className="text-left font-medium pb-1">Register</th>
                <th className="text-right font-medium pb-1">Start</th>
                <th className="text-right font-medium pb-1">End</th>
                <th className="text-right font-medium pb-1">Count</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={`${row.type}-${row.index}`} className="border-b border-border/50 last:border-0">
                  <td className="py-1 font-medium">{row.type}</td>
                  <td className="py-1 text-right tabular-nums">{row.startIndex}</td>
                  <td className="py-1 text-right tabular-nums">{row.end}</td>
                  <td className="py-1 text-right tabular-nums">{row.count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="text-xs text-muted-foreground">
            {liveDevice ? 'No scan ranges (device has no NATIVE points).' : 'Loading...'}
          </p>
        )
      ) : (
        <div className="space-y-3">
          {SCAN_RANGE_KINDS.map(kind => (
            <div key={kind}>
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs font-medium capitalize">{kind}</span>
                <Button variant="ghost" size="sm" className="h-6 gap-1 text-xs" onClick={() => editor.addRow(kind)}>
                  <Plus className="w-3 h-3" />Add Range
                </Button>
              </div>
              {editor.draft?.[kind].length === 0 ? (
                <p className="text-xs text-muted-foreground mb-2">No ranges</p>
              ) : (
                <div className="space-y-1 mb-2">
                  {editor.draft?.[kind].map((row, rowIndex) => (
                    <div key={rowIndex} className="flex items-center gap-2">
                      <Input
                        type="number" className="h-7 w-24" placeholder="Start"
                        value={row.start_index}
                        onChange={(event) => editor.updateRow(kind, rowIndex, 'start_index', event.target.value)}
                      />
                      <Input
                        type="number" className="h-7 w-24" placeholder="Count"
                        value={row.count}
                        onChange={(event) => editor.updateRow(kind, rowIndex, 'count', event.target.value)}
                      />
                      <Button variant="ghost" size="icon" className="h-7 w-7" onClick={() => editor.removeRow(kind, rowIndex)}>
                        <Trash2 className="w-3 h-3" />
                      </Button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
