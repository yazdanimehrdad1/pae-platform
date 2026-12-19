import { Plus, Settings2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { toast } from "@/shared/hooks/useToast";
import { useAddElement } from "../../hooks/useAddElement";
import { useSiteEditor } from "../../hooks/useSiteDraft";
import type { AssetSelectionKind } from "../../lib/editorSelection";

const ASSETS: { kind: AssetSelectionKind; label: string }[] = [
  { kind: "bess", label: "BESS" },
  { kind: "pv", label: "PV" },
  { kind: "loads", label: "Load" },
];

/** Above the diagram: the site-wide settings, and adding an element (it opens in the panel). */
export function EditorToolbar() {
  const { selection, select } = useSiteEditor();
  const { ready, canAddMeter, addAsset, addCollector, addMeter } = useAddElement();
  const loading = ready ? undefined : "Loading powerflow's starting values";
  return (
    <div className="flex flex-wrap items-center gap-2" data-editor-toolbar>
      <Button
        type="button"
        size="sm"
        variant={selection?.kind === "site" ? "secondary" : "outline"}
        className="gap-1"
        onClick={() => select({ kind: "site" })}
      >
        <Settings2 className="h-4 w-4" /> Site settings
      </Button>
      <span className="mx-1 h-6 w-px bg-border" aria-hidden="true" />
      {ASSETS.map(({ kind, label }) => (
        <Button
          key={kind}
          type="button"
          size="sm"
          variant="outline"
          className="gap-1"
          aria-label={`Add ${label}`}
          disabled={!ready}
          title={loading}
          onClick={() => {
            if (!addAsset(kind)) {
              toast({ title: `Can't add another ${label}`, description: "Its Modbus group is full (10 devices) or no profile exists." });
            }
          }}
        >
          <Plus className="h-4 w-4" /> {label}
        </Button>
      ))}
      <Button type="button" size="sm" variant="outline" className="gap-1" aria-label="Add collector" onClick={addCollector}>
        <Plus className="h-4 w-4" /> Collector
      </Button>
      <Button
        type="button"
        size="sm"
        variant="outline"
        className="gap-1"
        aria-label="Add meter"
        disabled={!canAddMeter}
        title={canAddMeter ? undefined : (loading ?? "Every transformer has a meter, or the meter group is full")}
        onClick={() => addMeter()}
      >
        <Plus className="h-4 w-4" /> Meter
      </Button>
    </div>
  );
}
