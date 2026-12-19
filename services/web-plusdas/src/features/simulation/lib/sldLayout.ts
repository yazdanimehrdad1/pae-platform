import type {
  BessConfig,
  CollectorConfig,
  GridConfig,
  LoadConfig,
  MeterConfig,
  PvConfig,
  SiteConfig,
  TransformerConfig,
} from '@/api/types/powerflow';

// A static single line diagram of a powerflow site, laid out top to bottom the way powerflow
// builds its network (powerflow network/topology.py):
//
//   utility source ─ grid equivalent ─ (POI line) ─ POI breaker ─ POI meter ─ POI bus
//   POI bus ─ loads on the POI (breaker, optional transformer)
//   POI bus ─ feeder line or closed switch ─ collector bus
//   collector bus ─ feeder line or closed switch ─ collector bus (a chain: one level lower)
//   collector bus ─ (feeder meter) ─ breaker ─ step-up transformer ─ LV bus ─ BESS / PV / load
//
// Every asset row sits below the deepest collector level, so assets line up across chains.
//
// Pure: config (and optionally the live injected conditions) in, shapes with coordinates out.
// SimulationSld.tsx only draws them. Without live conditions, breakers show the config's
// initial positions.

export type SldShapeKind =
  | 'source'
  | 'impedance'
  | 'line'
  | 'switch'
  | 'breaker'
  | 'meter'
  | 'bus'
  | 'transformer'
  | 'bess'
  | 'pv'
  | 'load';

export interface SldShape {
  id: string;
  kind: SldShapeKind;
  x: number; // centre (a bus: its left end)
  y: number; // centre
  width: number; // a bus: its length
  height: number;
  label: string;
  details: string[];
  breaker?: { id: string; closed: boolean }; // a breaker: its id ("poi" or the asset id)
  flags?: string[]; // an asset or meter: live conditions, e.g. "fault", "offline", "comm loss"
}

/** The live conditions the diagram reflects (the active site's, from GET /sim/conditions). */
export interface SldLive {
  openBreakers: Set<string>;
  faulted: Set<string>; // BESS/PV ids
  commLost: Set<string>; // asset ids, meter ids, and "poi_meter"
}

export interface SldLink {
  from: [number, number];
  to: [number, number];
}

export interface SldLayout {
  shapes: SldShape[];
  links: SldLink[];
  width: number;
  height: number;
}

export const COLUMN_WIDTH = 210;
const MARGIN_X = 40;
const ROW = 92;
const ASSET_BOX = { width: 180, height: 76 };
const DEVICE_BOX = { width: 44, height: 44 };
const SMALL_BOX = { width: 60, height: 30 };
const BREAKER_BOX = { width: 18, height: 18 };
const LEVEL_HEIGHT = ROW * 1.6; // one collector level: its tie and its bus

interface CollectorTree {
  roots: CollectorConfig[];
  children: Map<string, CollectorConfig[]>;
  maxDepth: number;
}

/** Collectors as powerflow chains them (`connected_to`). One whose parent is unknown, or that sits
 * in a loop (a draft powerflow would reject), is drawn from the POI so the diagram still shows it. */
export function collectorTree(collectors: CollectorConfig[]): CollectorTree {
  const ids = new Set(collectors.map((collector) => collector.id));
  const parentOf = (collector: CollectorConfig) => collector.connected_to ?? 'poi';
  const roots = collectors.filter((collector) => !ids.has(parentOf(collector)) || parentOf(collector) === collector.id);
  const children = new Map<string, CollectorConfig[]>();
  const placed = new Set<string>();
  let maxDepth = 0;
  const visit = (collector: CollectorConfig, depth: number) => {
    placed.add(collector.id);
    maxDepth = Math.max(maxDepth, depth);
    const below = collectors.filter((other) => parentOf(other) === collector.id && !placed.has(other.id) && other.id !== collector.id);
    children.set(collector.id, below);
    below.forEach((child) => placed.add(child.id));
    below.forEach((child) => visit(child, depth + 1));
  };
  roots.forEach((root) => visit(root, 0));
  for (const collector of collectors) {
    if (!placed.has(collector.id)) {
      roots.push(collector);
      visit(collector, 0);
    }
  }
  return { roots, children, maxDepth };
}

type Asset =
  | { kind: 'bess'; config: BessConfig }
  | { kind: 'pv'; config: PvConfig }
  | { kind: 'load'; config: LoadConfig };

const kw = (value: number) => `${Math.round(value).toLocaleString()} kW`;

function transformerDetails(transformer: TransformerConfig): string[] {
  return [
    `${Math.round(transformer.s_rated_kva).toLocaleString()} kVA`,
    `${transformer.vn_hv_kv}/${transformer.vn_lv_kv} kV · ${transformer.z_pct}%Z`,
  ];
}

function assetLabel(asset: Asset): string {
  return asset.config.name ?? asset.config.id;
}

function assetDetails(asset: Asset): string[] {
  switch (asset.kind) {
    case 'bess': {
      const { inverter, battery } = asset.config;
      return [
        `${Math.round(inverter.s_rated_kva).toLocaleString()} kVA · ±${kw(inverter.p_discharge_max_kw)}`,
        `${Math.round(battery.capacity_kwh).toLocaleString()} kWh · SoC ${battery.soc_min_pct ?? 5}–${battery.soc_max_pct ?? 95}%`,
      ];
    }
    case 'pv': {
      const { inverter, availability, dc_kwp } = asset.config;
      return [
        `${Math.round(inverter.s_rated_kva).toLocaleString()} kVA · ${kw(inverter.p_max_kw)}`,
        `${Math.round(dc_kwp).toLocaleString()} kWp · ${availability.scenario}`,
      ];
    }
    case 'load': {
      const { profile } = asset.config;
      return [`profile ${profile.scenario} ×${profile.scale ?? 1}`];
    }
  }
}

function transformerOf(asset: Asset): TransformerConfig | null {
  return asset.config.transformer ?? null;
}

function lvKv(asset: Asset, transformer: TransformerConfig | null): number | null {
  if (asset.kind === 'load') return transformer ? transformer.vn_lv_kv : null;
  return asset.config.inverter.v_lv_kv ?? transformer?.vn_lv_kv ?? null;
}

/** Shapes and links for a site, sized to its asset count. */
export function layoutSite(config: SiteConfig, live?: SldLive): SldLayout {
  const initiallyOpen = new Set<string>([
    ...(config.poi?.breaker?.closed === false ? ['poi'] : []),
    ...[...(config.bess ?? []), ...(config.pv ?? []), ...(config.loads ?? [])]
      .filter((asset) => asset.breaker?.closed === false)
      .map((asset) => asset.id),
  ]);
  const openBreakers = live?.openBreakers ?? initiallyOpen;
  const siteDead = openBreakers.has('poi');
  const commLost = live?.commLost ?? new Set<string>();
  const assetFlags = (id: string): string[] => [
    ...(live?.faulted.has(id) ? ['fault'] : []),
    ...(siteDead || openBreakers.has(id) ? ['offline'] : []),
    ...(commLost.has(id) ? ['comm loss'] : []),
  ];
  const meterFlags = (id: string): string[] => (commLost.has(id) ? ['comm loss'] : []);
  const grid: Partial<GridConfig> = config.grid ?? {};
  const gridKv = grid.vn_kv ?? 12.47;
  const collectors: CollectorConfig[] = config.collectors?.length ? config.collectors : [{ id: 'mv1', connected_to: 'poi' }];
  const meters = new Map<string, MeterConfig>((config.meters ?? []).map((meter) => [meter.transformer, meter]));
  const poiLoads: Asset[] = (config.loads ?? [])
    .filter((load) => (load.bus ?? 'poi') === 'poi')
    .map((load) => ({ kind: 'load', config: load }));
  const assetsOf = (collectorId: string): Asset[] => [
    ...(config.bess ?? [])
      .filter((bess) => (bess.collector ?? 'mv1') === collectorId)
      .map((bess): Asset => ({ kind: 'bess', config: bess })),
    ...(config.pv ?? [])
      .filter((pv) => (pv.collector ?? 'mv1') === collectorId)
      .map((pv): Asset => ({ kind: 'pv', config: pv })),
    ...(config.loads ?? [])
      .filter((load) => load.bus === collectorId)
      .map((load): Asset => ({ kind: 'load', config: load })),
  ];
  const tree = collectorTree(collectors);
  const spanOf = (collector: CollectorConfig): number =>
    Math.max(
      assetsOf(collector.id).length + (tree.children.get(collector.id) ?? []).reduce((sum, child) => sum + spanOf(child), 0),
      1,
    );
  const columns = poiLoads.length + tree.roots.reduce((sum, root) => sum + spanOf(root), 0);
  const width = MARGIN_X * 2 + Math.max(columns, 2) * COLUMN_WIDTH;
  const centre = width / 2;

  const shapes: SldShape[] = [];
  const links: SldLink[] = [];
  const add = (shape: SldShape) => {
    shapes.push(shape);
    return shape;
  };
  const link = (x1: number, y1: number, x2: number, y2: number) => links.push({ from: [x1, y1], to: [x2, y2] });
  // A breaker drawn on the middle of a vertical link (the link runs through it).
  const breakerOn = (id: string, x: number, y1: number, y2: number) =>
    add({
      id: `brk:${id}`, kind: 'breaker', x, y: (y1 + y2) / 2, ...BREAKER_BOX, label: `breaker ${id}`,
      details: [openBreakers.has(id) ? 'open' : 'closed'], breaker: { id, closed: !openBreakers.has(id) },
    });

  // Utility side, down the centre.
  let y = 50;
  add({
    id: 'source', kind: 'source', x: centre, y, ...DEVICE_BOX, label: 'Utility',
    details: [`${gridKv} kV`, `Ssc ${grid.sc_mva ?? 100} MVA · X/R ${grid.x_r ?? 5}`],
  });
  const chain: SldShape[] = [shapes[0]];
  y += ROW;
  chain.push(add({ id: 'grid_equivalent', kind: 'impedance', x: centre, y, ...SMALL_BOX, label: 'Grid equivalent', details: ['Z = V²/Ssc'] }));
  if (config.poi?.line) {
    y += ROW;
    const line = config.poi.line;
    chain.push(add({
      id: 'poi_line', kind: 'line', x: centre, y, ...SMALL_BOX, label: 'POI line',
      details: [`${line.length_km} km · ${line.r_ohm_per_km}+j${line.x_ohm_per_km} Ω/km`],
    }));
  }
  y += ROW;
  chain.push(add({
    id: 'poi_meter', kind: 'meter', x: centre, y, ...DEVICE_BOX, label: 'POI meter', details: ['+ = export'],
    flags: meterFlags('poi_meter'),
  }));
  chain.slice(1).forEach((shape, index) => link(centre, chain[index].y + chain[index].height / 2, centre, shape.y - shape.height / 2));
  // The POI breaker opens the branch on the grid side of the POI meter.
  const beforeMeter = chain[chain.length - 2];
  breakerOn('poi', centre, beforeMeter.y + beforeMeter.height / 2, y - DEVICE_BOX.height / 2);

  // POI bus across every column.
  y += ROW * 0.75;
  const poiBusY = y;
  const busLeft = MARGIN_X + COLUMN_WIDTH / 2 - 40;
  const busRight = width - MARGIN_X - COLUMN_WIDTH / 2 + 40;
  add({ id: 'bus:poi', kind: 'bus', x: busLeft, y: poiBusY, width: busRight - busLeft, height: 6, label: `POI ${gridKv} kV`, details: [] });
  link(centre, chain[chain.length - 1].y + DEVICE_BOX.height / 2, centre, poiBusY);

  // Each collector level: its feeder line or switch, then its bus.
  const tieY = (depth: number) => poiBusY + ROW * 0.8 + depth * LEVEL_HEIGHT;
  const collectorBusY = (depth: number) => tieY(depth) + ROW * 0.8;
  // Rows below the deepest bus: feeder meter, transformer (meter row + ROW), its LV bus, the asset box.
  const meterY = collectorBusY(tree.maxDepth) + ROW * 0.75;
  const assetY = meterY + ROW + ROW * 0.75 + ROW * 0.85;

  // One asset column: (meter) → (transformer → LV bus) → asset box, hanging from busY.
  const drawAsset = (asset: Asset, x: number, busY: number, startY: number) => {
    const transformer = transformerOf(asset);
    const meter = meters.get(asset.config.id);
    let top = busY;
    let rowY = startY;
    if (meter) {
      const shape = add({
        id: `meter:${meter.id}`, kind: 'meter', x, y: rowY, ...DEVICE_BOX, label: meter.name ?? meter.id,
        details: ['+ = toward bus'], flags: meterFlags(meter.id),
      });
      link(x, top, x, shape.y - shape.height / 2);
      top = shape.y + shape.height / 2;
    }
    rowY += ROW;
    if (transformer) {
      const shape = add({ id: `tx:${asset.config.id}`, kind: 'transformer', x, y: rowY, ...DEVICE_BOX, label: `tx:${asset.config.id}`, details: transformerDetails(transformer) });
      link(x, top, x, shape.y - shape.height / 2);
      breakerOn(asset.config.id, x, top, shape.y - shape.height / 2);
      const kv = lvKv(asset, transformer);
      const lvY = rowY + ROW * 0.75;
      add({ id: `bus:lv:${asset.config.id}`, kind: 'bus', x: x - 50, y: lvY, width: 100, height: 4, label: kv ? `${kv} kV` : 'LV', details: [] });
      link(x, shape.y + shape.height / 2, x, lvY);
      top = lvY;
    }
    const box = add({
      id: `${asset.kind}:${asset.config.id}`, kind: asset.kind, x, y: assetY, ...ASSET_BOX, label: assetLabel(asset),
      details: assetDetails(asset), flags: assetFlags(asset.config.id),
    });
    link(x, top, x, box.y - box.height / 2);
    if (!transformer) breakerOn(asset.config.id, x, top, box.y - box.height / 2);
  };

  let column = 0;
  const columnX = (index: number) => MARGIN_X + COLUMN_WIDTH * (index + 0.5);

  for (const load of poiLoads) {
    drawAsset(load, columnX(column), poiBusY, meterY);
    column += 1;
  }

  // A collector hangs from its parent's bus (the POI bus for a root) by its feeder line or switch,
  // over its own columns: its own assets first, then each chained collector's columns.
  const drawCollector = (collector: CollectorConfig, depth: number, parentBusY: number, startColumn: number) => {
    const span = spanOf(collector);
    const firstX = columnX(startColumn);
    const lastX = columnX(startColumn + span - 1);
    const midX = (firstX + lastX) / 2;
    const feeder = collector.feeder;
    const tie = add(
      feeder
        ? {
            id: `feeder:${collector.id}`, kind: 'line', x: midX, y: tieY(depth), ...SMALL_BOX, label: `feeder:${collector.id}`,
            details: [`${feeder.length_km} km`],
          }
        : { id: `sw:${collector.id}`, kind: 'switch', x: midX, y: tieY(depth), ...SMALL_BOX, label: `sw:${collector.id}`, details: ['closed'] },
    );
    link(midX, parentBusY, midX, tie.y - tie.height / 2);
    const busY = collectorBusY(depth);
    add({
      id: `bus:col:${collector.id}`, kind: 'bus', x: firstX - 70, y: busY, width: lastX - firstX + 140, height: 6,
      label: `${collector.id} ${gridKv} kV`, details: [],
    });
    link(midX, tie.y + tie.height / 2, midX, busY);
    const assets = assetsOf(collector.id);
    assets.forEach((asset, index) => drawAsset(asset, columnX(startColumn + index), busY, meterY));
    let childColumn = startColumn + assets.length;
    for (const child of tree.children.get(collector.id) ?? []) {
      drawCollector(child, depth + 1, busY, childColumn);
      childColumn += spanOf(child);
    }
  };

  for (const root of tree.roots) {
    drawCollector(root, 0, poiBusY, column);
    column += spanOf(root);
  }

  return { shapes, links, width, height: assetY + ASSET_BOX.height / 2 + 30 };
}
