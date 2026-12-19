import type {
  AssetDefaults,
  BessConfig,
  CollectorConfig,
  LoadConfig,
  MeterConfig,
  ModbusLayout,
  PvConfig,
  SiteConfig,
} from '@/api/types/powerflow';

// The site editor's draft: a whole powerflow SiteConfig, edited in place and saved with one PUT.
// Pure helpers only (no React): read and write a field by path, and the rules for adding,
// removing and renaming assets, collectors and meters. powerflow validates everything again on
// save; these keep the draft consistent so the user sees fewer errors.

export type DraftPath = readonly (string | number)[];

/** "bess.0.inverter.s_rated_kva": the same key FastAPI's validation errors use (loc without "body"). */
export const pathKey = (path: DraftPath) => path.join('.');

/** The value at `path`, or undefined when any step is missing. */
export function getAt(root: unknown, path: DraftPath): unknown {
  let value: unknown = root;
  for (const step of path) {
    if (value === null || typeof value !== 'object') return undefined;
    value = (value as Record<string | number, unknown>)[step];
  }
  return value;
}

/** A copy of `root` with `value` at `path` (copied along the path only). Undefined removes the
 * field, so powerflow applies its default. Missing objects on the way are created. */
export function setAt<T>(root: T, path: DraftPath, value: unknown): T {
  if (path.length === 0) return value as T;
  const [step, ...rest] = path;
  const container: unknown = root ?? (typeof step === 'number' ? [] : {});
  if (Array.isArray(container)) {
    const copy: unknown[] = [...container];
    copy[Number(step)] = setAt(copy[Number(step)], rest, value);
    return copy as T;
  }
  const copy: Record<string, unknown> = { ...(container as Record<string, unknown>) };
  const next = setAt(copy[step], rest, value);
  if (next === undefined) delete copy[step];
  else copy[step] = next;
  return copy as T;
}

// -- Modbus slots --------------------------------------------------------------------------------

// powerflow's Modbus layout (AssetDefaults.modbus_layout): each device owns `registers_per_device`
// registers at its group's base + registers_per_device × slot.
export type SlotGroup = 'bess' | 'pv' | 'loads' | 'meters';

interface Slotted {
  id: string;
  modbus_slot?: number | null;
}

function members(draft: SiteConfig, group: SlotGroup): Slotted[] {
  return (draft[group] ?? []) as Slotted[];
}

/** id → slot as powerflow resolves it: the stored slot, else the lowest free one in list order. */
export function resolveSlots(draft: SiteConfig, group: SlotGroup, layout: ModbusLayout): Map<string, number> {
  const items = members(draft, group);
  const taken = new Set(items.flatMap((item) => (item.modbus_slot == null ? [] : [item.modbus_slot])));
  const free = allSlots(group, layout).filter((slot) => !taken.has(slot));
  return new Map(items.map((item) => [item.id, item.modbus_slot ?? free.shift() ?? -1]));
}

function allSlots(group: SlotGroup, layout: ModbusLayout): number[] {
  const { first_slot: firstSlot, slots } = layout[group];
  return Array.from({ length: slots - firstSlot }, (_, index) => firstSlot + index);
}

/** The slots `id` may take: its own and every one no other member of the group holds. */
export function availableSlots(draft: SiteConfig, group: SlotGroup, layout: ModbusLayout, id?: string): number[] {
  const resolved = resolveSlots(draft, group, layout);
  const others = new Set([...resolved].filter(([memberId]) => memberId !== id).map(([, slot]) => slot));
  return allSlots(group, layout).filter((slot) => !others.has(slot));
}

/** The register range of the device in `slot`: [first, last]. */
export function slotRegisters(layout: ModbusLayout, group: SlotGroup, slot: number): [number, number] {
  const first = layout[group].base + slot * layout.registers_per_device;
  return [first, first + layout.registers_per_device - 1];
}

// -- ids ------------------------------------------------------------------------------------------

export const ID_PATTERN = /^[A-Za-z0-9_-]+$/;
export const POI_BUS_ID = 'poi';
export const DEFAULT_COLLECTOR_ID = 'mv1';

/** BESS, PV and load ids: one namespace in powerflow (and "poi" is reserved). */
export function assetIds(draft: SiteConfig): Set<string> {
  return new Set([...(draft.bess ?? []), ...(draft.pv ?? []), ...(draft.loads ?? [])].map((asset) => asset.id));
}

export function nextId(prefix: string, taken: Set<string>): string {
  let number = 1;
  while (taken.has(`${prefix}${number}`)) number += 1;
  return `${prefix}${number}`;
}

const ID_PREFIX = { bess: 'bess', pv: 'pv', loads: 'load' } as const;

/** Why `id` can't be used for an item of `group` (empty = fine). `current` is its id now. */
export function idProblem(draft: SiteConfig, group: SlotGroup | 'collectors', id: string, current: string): string | null {
  if (!ID_PATTERN.test(id)) return 'Letters, digits, _ and - only';
  if (id === POI_BUS_ID) return '"poi" is reserved';
  if (id === current) return null;
  const taken =
    group === 'collectors'
      ? new Set((draft.collectors ?? []).map((collector) => collector.id))
      : group === 'meters'
        ? new Set((draft.meters ?? []).map((meter) => meter.id))
        : assetIds(draft);
  return taken.has(id) ? `${id} is already used` : null;
}

/** Whether the stored site has this item (its id can't change: point names and Modbus use it). */
export function isStored(stored: SiteConfig, group: SlotGroup | 'collectors', id: string): boolean {
  return ((stored[group] ?? []) as { id: string }[]).some((item) => item.id === id);
}

// -- adding ---------------------------------------------------------------------------------------

type AssetGroup = 'bess' | 'pv' | 'loads';
type AssetOf<G extends AssetGroup> = G extends 'bess' ? BessConfig : G extends 'pv' ? PvConfig : LoadConfig;

/** powerflow's template for a new asset, fitted to the draft: a free id and slot, an existing
 * collector, and transformers on the draft's grid voltage. Null when the group is full or powerflow
 * had no template (e.g. no profile scenario exists). */
export function newAsset<G extends AssetGroup>(draft: SiteConfig, group: G, defaults: AssetDefaults): AssetOf<G> | null {
  const template = (group === 'bess' ? defaults.bess : group === 'pv' ? defaults.pv : defaults.load) as AssetOf<G> | null;
  const slot = availableSlots(draft, group, defaults.modbus_layout)[0];
  if (!template || slot === undefined) return null;
  const asset = structuredClone(template) as AssetOf<G> & { collector?: string; transformer?: { vn_hv_kv: number } | null };
  asset.id = nextId(ID_PREFIX[group], assetIds(draft));
  asset.modbus_slot = slot;
  const collectors = (draft.collectors ?? []).map((collector) => collector.id);
  if (group !== 'loads' && !collectors.includes(asset.collector ?? DEFAULT_COLLECTOR_ID)) {
    asset.collector = collectors[0] ?? DEFAULT_COLLECTOR_ID;
  }
  if (asset.transformer && draft.grid?.vn_kv) asset.transformer.vn_hv_kv = draft.grid.vn_kv;
  return asset;
}

export function addAsset<G extends AssetGroup>(draft: SiteConfig, group: G, asset: AssetOf<G>): SiteConfig {
  return { ...draft, [group]: [...((draft[group] ?? []) as AssetOf<G>[]), asset] };
}

/** A new collector hanging from the POI by a closed switch (no feeder line). */
export function newCollector(draft: SiteConfig): CollectorConfig {
  const taken = new Set([...(draft.collectors ?? []).map((collector) => collector.id), POI_BUS_ID]);
  return { id: nextId('mv', taken), connected_to: POI_BUS_ID, feeder: null };
}

/** The BESS/PV/loads (with a transformer) that have no feeder meter yet: what a new meter can meter. */
export function unmeteredTransformers(draft: SiteConfig, keep?: string): string[] {
  const metered = new Set((draft.meters ?? []).map((meter) => meter.transformer).filter((target) => target !== keep));
  return [
    ...(draft.bess ?? []).map((bess) => bess.id),
    ...(draft.pv ?? []).map((pv) => pv.id),
    ...(draft.loads ?? []).filter((load) => load.transformer).map((load) => load.id),
  ].filter((id) => !metered.has(id));
}

/** A feeder meter on `target` (default: the first unmetered transformer), in a free slot. Null
 * when the target already has one or isn't a transformer, or no slot is left. */
export function newMeter(draft: SiteConfig, layout: ModbusLayout, target = unmeteredTransformers(draft)[0]): MeterConfig | null {
  const slot = availableSlots(draft, 'meters', layout)[0];
  if (target === undefined || slot === undefined || !unmeteredTransformers(draft).includes(target)) return null;
  const taken = new Set((draft.meters ?? []).map((meter) => meter.id));
  const id = taken.has(`m_${target}`) ? nextId(`m_${target}_`, taken) : `m_${target}`;
  return { id, name: null, modbus_slot: slot, transformer: target };
}

// -- removing -------------------------------------------------------------------------------------

/** The feeder meters on an asset's transformer: removed with it (a meter can't outlive it). */
export function metersOf(draft: SiteConfig, assetId: string): MeterConfig[] {
  return (draft.meters ?? []).filter((meter) => meter.transformer === assetId);
}

export function removeAsset(draft: SiteConfig, group: AssetGroup, id: string): SiteConfig {
  return {
    ...draft,
    [group]: ((draft[group] ?? []) as { id: string }[]).filter((asset) => asset.id !== id),
    meters: (draft.meters ?? []).filter((meter) => meter.transformer !== id),
  };
}

export function removeMeter(draft: SiteConfig, id: string): SiteConfig {
  return { ...draft, meters: (draft.meters ?? []).filter((meter) => meter.id !== id) };
}

/** The assets connected to a collector: it can't be removed while it has any. */
export function collectorUsers(draft: SiteConfig, collectorId: string): string[] {
  return [
    ...(draft.bess ?? []).filter((bess) => (bess.collector ?? DEFAULT_COLLECTOR_ID) === collectorId),
    ...(draft.pv ?? []).filter((pv) => (pv.collector ?? DEFAULT_COLLECTOR_ID) === collectorId),
    ...(draft.loads ?? []).filter((load) => load.bus === collectorId),
  ].map((asset) => asset.id);
}

/** The bus a collector hangs from: "poi" or another collector's id. */
export const collectorParent = (collector: { connected_to?: string }) => collector.connected_to ?? POI_BUS_ID;

/** The collectors that hang directly from `collectorId`. */
export function collectorChildren(draft: SiteConfig, collectorId: string): string[] {
  return (draft.collectors ?? []).filter((collector) => collectorParent(collector) === collectorId).map((collector) => collector.id);
}

/** Every collector below `collectorId` in its chain (children, their children, ...). */
export function collectorDescendants(draft: SiteConfig, collectorId: string): Set<string> {
  const found = new Set<string>();
  const pending = [collectorId];
  while (pending.length > 0) {
    for (const child of collectorChildren(draft, pending.pop() as string)) {
      if (!found.has(child) && child !== collectorId) {
        found.add(child);
        pending.push(child);
      }
    }
  }
  return found;
}

/** Where a collector may hang from: the POI, or any collector but itself and those below it (no loops). */
export function collectorParentOptions(draft: SiteConfig, collectorId: string): string[] {
  const below = collectorDescendants(draft, collectorId);
  return [
    POI_BUS_ID,
    ...(draft.collectors ?? []).map((collector) => collector.id).filter((id) => id !== collectorId && !below.has(id)),
  ];
}

export function removeCollector(draft: SiteConfig, id: string): SiteConfig {
  return { ...draft, collectors: (draft.collectors ?? []).filter((collector) => collector.id !== id) };
}

// -- renaming (only items the stored site doesn't have yet) -----------------------------------

/** Rename a new asset, and the meters that point at it. */
export function renameAsset(draft: SiteConfig, group: AssetGroup, from: string, to: string): SiteConfig {
  return {
    ...draft,
    [group]: ((draft[group] ?? []) as { id: string }[]).map((asset) => (asset.id === from ? { ...asset, id: to } : asset)),
    meters: (draft.meters ?? []).map((meter) => (meter.transformer === from ? { ...meter, transformer: to } : meter)),
  };
}

export function renameMeter(draft: SiteConfig, from: string, to: string): SiteConfig {
  return { ...draft, meters: (draft.meters ?? []).map((meter) => (meter.id === from ? { ...meter, id: to } : meter)) };
}

/** Rename a new collector, and what connects to it. */
export function renameCollector(draft: SiteConfig, from: string, to: string): SiteConfig {
  const renamed: SiteConfig = {
    ...draft,
    collectors: (draft.collectors ?? []).map((collector) => (collector.id === from ? { ...collector, id: to } : collector)),
    bess: (draft.bess ?? []).map((bess) => ((bess.collector ?? DEFAULT_COLLECTOR_ID) === from ? { ...bess, collector: to } : bess)),
    pv: (draft.pv ?? []).map((pv) => ((pv.collector ?? DEFAULT_COLLECTOR_ID) === from ? { ...pv, collector: to } : pv)),
    loads: (draft.loads ?? []).map((load) => (load.bus === from ? { ...load, bus: to } : load)),
  };
  // Collectors hanging from it follow the new name.
  return {
    ...renamed,
    collectors: (renamed.collectors ?? []).map((collector) =>
      collector.connected_to === from ? { ...collector, connected_to: to } : collector,
    ),
  };
}

// powerflow's site names (storage/names.py): lowercase letters, digits, _ and -.
const SITE_NAME_PATTERN = /^[a-z0-9_-]+$/;

/** Why `name` can't name a new stored site (null = fine). */
export function siteNameProblem(name: string, taken: string[]): string | null {
  if (!SITE_NAME_PATTERN.test(name)) return 'Lowercase letters, digits, _ and - only';
  if (taken.includes(name)) return `${name} already exists`;
  return null;
}

/** Whether saving the draft changes the stored site. */
export function hasDraftChanges(stored: SiteConfig, draft: SiteConfig): boolean {
  return JSON.stringify(stored) !== JSON.stringify(draft);
}
