import type { SiteConfig } from '@/api/types/powerflow';
import type { DraftPath } from './siteDraft';

// What the site editor's panel shows: one element of the draft, picked on the single line diagram
// (or the toolbar). Pure: which element a diagram shape belongs to (lib/sldLayout.ts names the
// shapes), which element a powerflow error path is about, and a key to compare them by.

export type AssetSelectionKind = 'bess' | 'pv' | 'loads';

export type EditorSelection =
  | { kind: 'site' } // name, simulation and interfaces: not drawn
  | { kind: 'grid' } // utility, grid equivalent, POI line, POI breaker, POI meter, POI bus
  | { kind: 'collector'; id: string }
  | { kind: AssetSelectionKind; id: string }
  | { kind: 'meter'; id: string };

/** "bess:bess1", "grid": equal keys = the same element. */
export function selectionKey(selection: EditorSelection): string {
  return 'id' in selection ? `${selection.kind}:${selection.id}` : selection.kind;
}

const GRID_SHAPES = new Set(['source', 'grid_equivalent', 'poi_line', 'poi_meter', 'brk:poi', 'bus:poi']);
const COLLECTOR_SHAPE_PREFIXES = ['bus:col:', 'feeder:', 'sw:'];
// An asset's breaker, transformer and LV bus belong to it.
const ASSET_PART_PREFIXES = ['brk:', 'tx:', 'bus:lv:'];
const ASSET_BOX_PREFIXES: Record<string, AssetSelectionKind> = { 'bess:': 'bess', 'pv:': 'pv', 'load:': 'loads' };

function assetSelection(draft: SiteConfig, id: string): EditorSelection | null {
  for (const kind of ['bess', 'pv', 'loads'] as const) {
    if ((draft[kind] ?? []).some((asset) => asset.id === id)) return { kind, id };
  }
  return null;
}

/** The element a diagram shape (lib/sldLayout.ts's shape id) belongs to; null for none. */
export function selectionOfShape(draft: SiteConfig, shapeId: string): EditorSelection | null {
  if (GRID_SHAPES.has(shapeId)) return { kind: 'grid' };
  const collectorPrefix = COLLECTOR_SHAPE_PREFIXES.find((prefix) => shapeId.startsWith(prefix));
  if (collectorPrefix) return { kind: 'collector', id: shapeId.slice(collectorPrefix.length) };
  if (shapeId.startsWith('meter:')) return { kind: 'meter', id: shapeId.slice('meter:'.length) };
  const partPrefix = ASSET_PART_PREFIXES.find((prefix) => shapeId.startsWith(prefix));
  if (partPrefix) return assetSelection(draft, shapeId.slice(partPrefix.length));
  const boxPrefix = Object.keys(ASSET_BOX_PREFIXES).find((prefix) => shapeId.startsWith(prefix));
  if (boxPrefix) return { kind: ASSET_BOX_PREFIXES[boxPrefix], id: shapeId.slice(boxPrefix.length) };
  return null;
}

const LIST_SELECTIONS: Record<string, 'bess' | 'pv' | 'loads' | 'collector' | 'meter'> = {
  bess: 'bess',
  pv: 'pv',
  loads: 'loads',
  collectors: 'collector',
  meters: 'meter',
};

/** The element a draft path is about ("bess.0.inverter" → that BESS); null for the whole site. */
export function selectionOfPath(draft: SiteConfig, path: DraftPath): EditorSelection | null {
  const [field, index] = path;
  if (field === 'grid' || field === 'poi') return { kind: 'grid' };
  if (field === 'site' || field === 'simulation' || field === 'interfaces') return { kind: 'site' };
  const kind = typeof field === 'string' ? LIST_SELECTIONS[field] : undefined;
  if (!kind || typeof index !== 'number') return null;
  const item = (draft[field as 'bess' | 'pv' | 'loads' | 'collectors' | 'meters'] ?? [])[index];
  return item ? { kind, id: item.id } : null;
}

/** "bess.0.inverter" (an error's key) → ["bess", 0, "inverter"]. */
export function pathOfKey(key: string): DraftPath {
  return key === '' ? [] : key.split('.').map((step) => (/^\d+$/.test(step) ? Number(step) : step));
}

/** The keys of the elements that have validation errors (anything under them). */
export function erroredSelectionKeys(draft: SiteConfig, errorKeys: Iterable<string>): Set<string> {
  const keys = new Set<string>();
  for (const errorKey of errorKeys) {
    const selection = selectionOfPath(draft, pathOfKey(errorKey));
    if (selection) keys.add(selectionKey(selection));
  }
  return keys;
}

/** Whether the element is still in the draft (it may have been removed or renamed). */
export function selectionExists(draft: SiteConfig, selection: EditorSelection): boolean {
  switch (selection.kind) {
    case 'site':
    case 'grid':
      return true;
    case 'collector':
      return (draft.collectors ?? []).some((collector) => collector.id === selection.id);
    case 'meter':
      return (draft.meters ?? []).some((meter) => meter.id === selection.id);
    default:
      return (draft[selection.kind] ?? []).some((asset) => asset.id === selection.id);
  }
}
