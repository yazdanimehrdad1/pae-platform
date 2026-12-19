import type { AssetSelectionKind } from "../lib/editorSelection";
import { addAsset, newAsset, newCollector, newMeter } from "../lib/siteDraft";
import { useSiteEditor } from "./useSiteDraft";

/** Adding an element to the editor's draft (toolbar, an asset's "Add feeder meter"): it starts
 * from powerflow's starting values with a free id and Modbus slot, and is selected at once so its
 * fields open. Each add returns false when it can't (group full, nothing left to meter). */
export function useAddElement() {
  const { draft, setDraft, defaults, select } = useSiteEditor();
  const layout = defaults?.modbus_layout;

  const addAssetOf = (kind: AssetSelectionKind): boolean => {
    const asset = defaults ? newAsset(draft, kind, defaults) : null;
    if (!asset) return false;
    setDraft((current) => addAsset(current, kind, asset));
    select({ kind, id: asset.id });
    return true;
  };

  const addCollector = () => {
    const collector = newCollector(draft);
    setDraft((current) => ({ ...current, collectors: [...(current.collectors ?? []), collector] }));
    select({ kind: "collector", id: collector.id });
  };

  /** A feeder meter on `target`'s transformer (default: the first one without a meter). */
  const addMeter = (target?: string): boolean => {
    const meter = layout ? newMeter(draft, layout, target) : null;
    if (!meter) return false;
    setDraft((current) => ({ ...current, meters: [...(current.meters ?? []), meter] }));
    select({ kind: "meter", id: meter.id });
    return true;
  };

  return {
    ready: defaults !== undefined,
    canAddMeter: layout !== undefined && newMeter(draft, layout) !== null,
    addAsset: addAssetOf,
    addCollector,
    addMeter,
  };
}
