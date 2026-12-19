import { MousePointerClick } from "lucide-react";
import type { EditorSelection } from "../../lib/editorSelection";
import { BessEditor, LoadEditor, MeterEditor, PvEditor } from "./AssetEditors";
import { CollectorEditor, GridPoiEditor, SiteSettingsEditor } from "./NetworkEditors";

/** The fields of the selected element, or a hint when nothing is selected. */
export function ElementInspector({ selection }: { selection: EditorSelection | null }) {
  if (!selection) {
    return (
      <div className="flex flex-col items-center gap-2 py-10 text-center text-sm text-muted-foreground" data-inspector="none">
        <MousePointerClick className="h-6 w-6" aria-hidden="true" />
        <p>Click an element on the diagram to edit it, or add one with the buttons above the diagram.</p>
        <p>Site-wide settings (name, simulation, interfaces) are under Site settings.</p>
      </div>
    );
  }
  switch (selection.kind) {
    case "site":
      return <SiteSettingsEditor />;
    case "grid":
      return <GridPoiEditor />;
    case "collector":
      return <CollectorEditor id={selection.id} />;
    case "bess":
      return <BessEditor id={selection.id} />;
    case "pv":
      return <PvEditor id={selection.id} />;
    case "loads":
      return <LoadEditor id={selection.id} />;
    case "meter":
      return <MeterEditor id={selection.id} />;
  }
}
