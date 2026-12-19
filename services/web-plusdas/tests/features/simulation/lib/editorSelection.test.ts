import { describe, expect, it } from 'vitest';
import type { SiteConfig } from '@/api/types/powerflow';
import {
  erroredSelectionKeys,
  pathOfKey,
  selectionExists,
  selectionKey,
  selectionOfPath,
  selectionOfShape,
} from '@/features/simulation/lib/editorSelection';
import { layoutSite } from '@/features/simulation/lib/sldLayout';
import { REFERENCE_SITE } from '../fixtures';

const site = (): SiteConfig => structuredClone(REFERENCE_SITE);

describe('editor selection', () => {
  it('maps every part of the diagram to the element it belongs to', () => {
    const draft = site();
    expect(selectionOfShape(draft, 'source')).toEqual({ kind: 'grid' });
    expect(selectionOfShape(draft, 'brk:poi')).toEqual({ kind: 'grid' });
    expect(selectionOfShape(draft, 'bus:poi')).toEqual({ kind: 'grid' });
    expect(selectionOfShape(draft, 'bus:col:mv1')).toEqual({ kind: 'collector', id: 'mv1' });
    expect(selectionOfShape(draft, 'sw:mv1')).toEqual({ kind: 'collector', id: 'mv1' });
    expect(selectionOfShape(draft, 'feeder:mv2')).toEqual({ kind: 'collector', id: 'mv2' });
    expect(selectionOfShape(draft, 'meter:m_pv1')).toEqual({ kind: 'meter', id: 'm_pv1' });
    expect(selectionOfShape(draft, 'tx:bess2')).toEqual({ kind: 'bess', id: 'bess2' });
    expect(selectionOfShape(draft, 'brk:pv1')).toEqual({ kind: 'pv', id: 'pv1' });
    expect(selectionOfShape(draft, 'bus:lv:bess1')).toEqual({ kind: 'bess', id: 'bess1' });
    expect(selectionOfShape(draft, 'load:load1')).toEqual({ kind: 'loads', id: 'load1' });
    expect(selectionOfShape(draft, 'brk:gone')).toBeNull();
  });

  it('every shape the layout draws can be picked', () => {
    const draft = site();
    for (const shape of layoutSite(draft).shapes) {
      expect(selectionOfShape(draft, shape.id), shape.id).not.toBeNull();
    }
  });

  it('finds the element an error is about', () => {
    const draft = site();
    expect(pathOfKey('bess.1.inverter.s_rated_kva')).toEqual(['bess', 1, 'inverter', 's_rated_kva']);
    expect(selectionOfPath(draft, ['bess', 1, 'inverter'])).toEqual({ kind: 'bess', id: 'bess2' });
    expect(selectionOfPath(draft, ['meters', 0])).toEqual({ kind: 'meter', id: 'm_bess1' });
    expect(selectionOfPath(draft, ['poi', 'line'])).toEqual({ kind: 'grid' });
    expect(selectionOfPath(draft, ['simulation', 'speed'])).toEqual({ kind: 'site' });
    expect(selectionOfPath(draft, [])).toBeNull();
    expect(selectionOfPath(draft, ['bess', 9])).toBeNull();
    expect(erroredSelectionKeys(draft, ['bess.0.battery', 'grid.sc_mva', ''])).toEqual(new Set(['bess:bess1', 'grid']));
  });

  it('knows when the selected element is gone', () => {
    const draft = site();
    expect(selectionKey({ kind: 'bess', id: 'bess1' })).toBe('bess:bess1');
    expect(selectionExists(draft, { kind: 'bess', id: 'bess1' })).toBe(true);
    expect(selectionExists({ ...draft, bess: [] }, { kind: 'bess', id: 'bess1' })).toBe(false);
    expect(selectionExists(draft, { kind: 'collector', id: 'mv9' })).toBe(false);
    expect(selectionExists(draft, { kind: 'site' })).toBe(true);
  });
});
