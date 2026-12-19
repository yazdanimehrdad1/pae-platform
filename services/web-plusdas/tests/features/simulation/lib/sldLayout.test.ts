import { describe, expect, it } from 'vitest';
import type { SiteConfig } from '@/api/types/powerflow';
import { collectorTree, layoutSite, type SldShape } from '@/features/simulation/lib/sldLayout';
import { CHAINED_SITE, REFERENCE_SITE, TWO_COLLECTOR_SITE } from '../fixtures';

const ids = (shapes: SldShape[]) => shapes.map((shape) => shape.id);

function boxesOverlap(a: SldShape, b: SldShape): boolean {
  return (
    Math.abs(a.x - b.x) < (a.width + b.width) / 2 && Math.abs(a.y - b.y) < (a.height + b.height) / 2
  );
}

describe('layoutSite', () => {
  it('draws the utility side, the POI and every asset of the reference site', () => {
    const { shapes } = layoutSite(REFERENCE_SITE);
    expect(ids(shapes)).toEqual(
      expect.arrayContaining([
        'source', 'grid_equivalent', 'poi_line', 'poi_meter', 'bus:poi', 'sw:mv1', 'bus:col:mv1',
        'bess:bess1', 'bess:bess2', 'pv:pv1', 'load:load1',
        'tx:bess1', 'tx:bess2', 'tx:pv1',
        'meter:m_bess1', 'meter:m_bess2', 'meter:m_pv1',
      ]),
    );
    const bess = shapes.find((shape) => shape.id === 'bess:bess1')!;
    expect(bess.details.join(' ')).toContain('10,000 kWh');
    expect(shapes.find((shape) => shape.id === 'tx:pv1')!.details.join(' ')).toContain('12.47/0.48 kV');
  });

  it('draws the POI line only when configured, and a feeder or a switch per collector', () => {
    const { shapes } = layoutSite(TWO_COLLECTOR_SITE);
    expect(ids(shapes)).not.toContain('poi_line');
    expect(ids(shapes)).toEqual(expect.arrayContaining(['feeder:mv1', 'feeder:mv2', 'bus:col:mv1', 'bus:col:mv2']));
    expect(ids(shapes)).not.toContain('sw:mv1');
    // The load's own transformer is drawn; no meters configured here.
    expect(ids(shapes)).toContain('tx:load1');
    expect(shapes.some((shape) => shape.kind === 'meter' && shape.id !== 'poi_meter')).toBe(false);
  });

  it('keeps asset boxes apart and inside the diagram', () => {
    for (const site of [REFERENCE_SITE, TWO_COLLECTOR_SITE, CHAINED_SITE]) {
      const layout = layoutSite(site);
      const boxes = layout.shapes.filter((shape) => ['bess', 'pv', 'load'].includes(shape.kind));
      for (const [index, box] of boxes.entries()) {
        expect(box.x - box.width / 2).toBeGreaterThanOrEqual(0);
        expect(box.x + box.width / 2).toBeLessThanOrEqual(layout.width);
        for (const other of boxes.slice(index + 1)) expect(boxesOverlap(box, other)).toBe(false);
      }
    }
  });
});

describe('layoutSite breakers and live conditions', () => {
  const breakers = (shapes: SldShape[]) =>
    shapes.filter((shape) => shape.kind === 'breaker').map((shape) => [shape.breaker?.id, shape.breaker?.closed]);

  it('draws the POI breaker and one per asset, closed by default', () => {
    expect(breakers(layoutSite(REFERENCE_SITE).shapes)).toEqual([
      ['poi', true],
      ['load1', true],
      ['bess1', true],
      ['bess2', true],
      ['pv1', true],
    ]);
  });

  it('shows the live positions and flags assets', () => {
    const { shapes } = layoutSite(REFERENCE_SITE, {
      openBreakers: new Set(['bess1']),
      faulted: new Set(['pv1']),
      commLost: new Set(['m_bess2', 'poi_meter']),
    });
    expect(breakers(shapes).find(([id]) => id === 'bess1')).toEqual(['bess1', false]);
    const flags = (id: string) => shapes.find((shape) => shape.id === id)?.flags;
    expect(flags('bess:bess1')).toEqual(['offline']);
    expect(flags('pv:pv1')).toEqual(['fault']);
    expect(flags('meter:m_bess2')).toEqual(['comm loss']);
    expect(flags('poi_meter')).toEqual(['comm loss']);
  });

  it('an open POI breaker takes every asset offline', () => {
    const { shapes } = layoutSite(REFERENCE_SITE, {
      openBreakers: new Set(['poi']),
      faulted: new Set(),
      commLost: new Set(),
    });
    const assets = shapes.filter((shape) => ['bess', 'pv', 'load'].includes(shape.kind));
    expect(assets.every((shape) => shape.flags?.includes('offline'))).toBe(true);
  });

  it('uses the config breaker positions without live conditions', () => {
    const site = structuredClone(REFERENCE_SITE);
    site.pv![0].breaker = { closed: false };
    expect(breakers(layoutSite(site).shapes).find(([id]) => id === 'pv1')).toEqual(['pv1', false]);
  });
});

describe('layoutSite collector chains', () => {
  const byId = (site: SiteConfig) => new Map(layoutSite(site).shapes.map((shape) => [shape.id, shape]));

  it('hangs a chained collector one level below its parent, under its bus', () => {
    const shapes = byId(CHAINED_SITE);
    const [mv1, mv2, mv3] = ['bus:col:mv1', 'bus:col:mv2', 'bus:col:mv3'].map((id) => shapes.get(id)!);
    expect(mv2.y).toBeGreaterThan(mv1.y);
    expect(mv3.y).toBeGreaterThan(mv2.y);
    // mv2's feeder sits between the two buses, within mv1's bus.
    const feeder = shapes.get('feeder:mv2')!;
    expect(feeder.y).toBeGreaterThan(mv1.y);
    expect(feeder.y).toBeLessThan(mv2.y);
    expect(feeder.x).toBeGreaterThanOrEqual(mv1.x);
    expect(feeder.x).toBeLessThanOrEqual(mv1.x + mv1.width);
    expect(shapes.get('sw:mv3')).toBeTruthy();
    // Asset boxes line up below the deepest level.
    expect(shapes.get('bess:bess1')!.y).toBe(shapes.get('bess:bess3')!.y);
    expect(shapes.get('bess:bess1')!.y).toBeGreaterThan(mv3.y);
  });

  it('still draws collectors in a loop powerflow would reject, from the POI', () => {
    const looped = {
      ...CHAINED_SITE,
      collectors: [
        { id: 'mv1', connected_to: 'poi' },
        { id: 'mv2', connected_to: 'mv3' },
        { id: 'mv3', connected_to: 'mv2' },
      ],
    } as SiteConfig;
    const tree = collectorTree(looped.collectors!);
    expect(tree.roots.map((root) => root.id)).toEqual(['mv1', 'mv2']);
    expect(tree.children.get('mv2')!.map((child) => child.id)).toEqual(['mv3']);
    const shapes = byId(looped);
    for (const id of ['mv1', 'mv2', 'mv3']) expect(shapes.get(`bus:col:${id}`)).toBeTruthy();
  });
});
