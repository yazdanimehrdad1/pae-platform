import { describe, expect, it } from 'vitest';
import type { AssetDefaults, SiteConfig } from '@/api/types/powerflow';
import {
  addAsset,
  availableSlots,
  collectorChildren,
  collectorDescendants,
  collectorParentOptions,
  collectorUsers,
  getAt,
  hasDraftChanges,
  idProblem,
  newAsset,
  newCollector,
  newMeter,
  removeAsset,
  renameAsset,
  renameCollector,
  resolveSlots,
  setAt,
  siteNameProblem,
  slotRegisters,
  unmeteredTransformers,
} from '@/features/simulation/lib/siteDraft';
import { CHAINED_SITE, MODBUS_LAYOUT, REFERENCE_SITE } from '../fixtures';

const site = (): SiteConfig => structuredClone(REFERENCE_SITE);

const DEFAULTS = {
  bess: { ...structuredClone(REFERENCE_SITE.bess![0]), id: 'bess3', modbus_slot: 2 },
  pv: { ...structuredClone(REFERENCE_SITE.pv![0]), id: 'pv2', modbus_slot: 1 },
  load: { ...structuredClone(REFERENCE_SITE.loads![0]), id: 'load2', modbus_slot: 1 },
  collector: { id: 'mv2', feeder: null },
  meter: null,
  line: { length_km: 1, r_ohm_per_km: 0.306, x_ohm_per_km: 0.35, c_nf_per_km: 0, max_i_ka: 0.6 },
  modbus_layout: MODBUS_LAYOUT,
} as AssetDefaults;

describe('paths', () => {
  it('reads and writes a nested field without touching the original', () => {
    const draft = site();
    const edited = setAt(draft, ['bess', 1, 'inverter', 's_rated_kva'], 3000);
    expect(getAt(edited, ['bess', 1, 'inverter', 's_rated_kva'])).toBe(3000);
    expect(getAt(draft, ['bess', 1, 'inverter', 's_rated_kva'])).toBe(2750);
    expect(edited.bess![0]).toBe(draft.bess![0]); // untouched branches are shared
    expect(getAt(edited, ['nope', 3, 'x'])).toBeUndefined();
  });

  it('removes a field set to undefined (powerflow applies its default) and creates missing objects', () => {
    const cleared = setAt(site(), ['bess', 0, 'inverter', 'v_lv_kv'], undefined);
    expect('v_lv_kv' in cleared.bess![0].inverter).toBe(false);
    const created = setAt(site(), ['bess', 0, 'breaker', 'closed'], false);
    expect(created.bess![0].breaker).toEqual({ closed: false });
  });
});

describe('Modbus slots', () => {
  it('resolves missing slots to the lowest free one, in list order', () => {
    const draft = setAt(site(), ['bess', 1, 'modbus_slot'], 0);
    expect(resolveSlots(draft, 'bess', MODBUS_LAYOUT)).toEqual(new Map([['bess1', 1], ['bess2', 0]]));
    expect(resolveSlots(site(), 'meters', MODBUS_LAYOUT)).toEqual(new Map([['m_bess1', 1], ['m_bess2', 2], ['m_pv1', 3]]));
  });

  it('offers an asset its own slot and the free ones', () => {
    expect(availableSlots(site(), 'bess', MODBUS_LAYOUT, 'bess1')).toEqual([0, 2, 3, 4, 5, 6, 7, 8, 9]);
    expect(availableSlots(site(), 'meters', MODBUS_LAYOUT)).toEqual([4, 5, 6, 7, 8, 9]);
    expect(slotRegisters(MODBUS_LAYOUT, 'bess', 2)).toEqual([1200, 1299]);
    expect(slotRegisters(MODBUS_LAYOUT, 'meters', 1)).toEqual([4100, 4199]);
  });

  it('keeps every other slot when an asset is removed', () => {
    const removed = removeAsset(site(), 'bess', 'bess1');
    // bess2 had no stored slot: it would take slot 0. The editor always works on stored slots.
    const stored = setAt(setAt(site(), ['bess', 0, 'modbus_slot'], 0), ['bess', 1, 'modbus_slot'], 1);
    expect(resolveSlots(removeAsset(stored, 'bess', 'bess1'), 'bess', MODBUS_LAYOUT).get('bess2')).toBe(1);
    expect(resolveSlots(removed, 'bess', MODBUS_LAYOUT).get('bess2')).toBe(0);
  });
});

describe('adding', () => {
  it('fits powerflow\'s template to the draft: free id and slot, existing collector, grid voltage', () => {
    let draft = setAt(site(), ['grid', 'vn_kv'], 13.8);
    draft = addAsset(draft, 'bess', newAsset(draft, 'bess', DEFAULTS)!);
    const second = newAsset(draft, 'bess', DEFAULTS)!;
    expect(second.id).toBe('bess4');
    expect(second.modbus_slot).toBe(3);
    expect(second.collector).toBe('mv1');
    expect(second.transformer.vn_hv_kv).toBe(13.8);
    expect(DEFAULTS.bess!.transformer.vn_hv_kv).toBe(12.47); // the template is copied
  });

  it('gives nothing when the group is full', () => {
    let draft = site();
    for (let count = 0; count < 8; count += 1) draft = addAsset(draft, 'bess', newAsset(draft, 'bess', DEFAULTS)!);
    expect(draft.bess).toHaveLength(10);
    expect(newAsset(draft, 'bess', DEFAULTS)).toBeNull();
  });

  it('adds a collector and a meter on a transformer that has none', () => {
    expect(newCollector(site())).toEqual({ id: 'mv2', connected_to: 'poi', feeder: null });
    expect(newMeter(site(), MODBUS_LAYOUT)).toBeNull(); // every BESS and PV is metered
    const draft = addAsset(site(), 'bess', newAsset(site(), 'bess', DEFAULTS)!);
    expect(unmeteredTransformers(draft)).toEqual(['bess3']);
    expect(newMeter(draft, MODBUS_LAYOUT)).toEqual({ id: 'm_bess3', name: null, modbus_slot: 4, transformer: 'bess3' });
    // For a named asset: only one that has no meter yet.
    expect(newMeter(draft, MODBUS_LAYOUT, 'bess3')?.transformer).toBe('bess3');
    expect(newMeter(draft, MODBUS_LAYOUT, 'bess1')).toBeNull();
    expect(newMeter(draft, MODBUS_LAYOUT, 'load1')).toBeNull(); // no transformer of its own
  });
});

describe('removing and renaming', () => {
  it('removes an asset with its feeder meter', () => {
    const draft = removeAsset(site(), 'bess', 'bess1');
    expect(draft.bess!.map((bess) => bess.id)).toEqual(['bess2']);
    expect(draft.meters!.map((meter) => meter.id)).toEqual(['m_bess2', 'm_pv1']);
  });

  it('knows what is connected to a collector', () => {
    expect(collectorUsers(site(), 'mv1')).toEqual(['bess1', 'bess2', 'pv1']);
    expect(collectorUsers(site(), 'mv9')).toEqual([]);
  });

  it('carries references along a rename', () => {
    const asset = renameAsset(site(), 'bess', 'bess1', 'battery_a');
    expect(asset.meters![0].transformer).toBe('battery_a');
    const collector = renameCollector(site(), 'mv1', 'north');
    expect(collector.collectors![0].id).toBe('north');
    expect(collector.bess!.every((bess) => bess.collector === 'north')).toBe(true);
    expect(collector.loads![0].bus).toBe('poi');
    const chained = renameCollector(CHAINED_SITE, 'mv2', 'south');
    expect(chained.collectors!.map((item) => [item.id, item.connected_to])).toEqual([
      ['mv1', 'poi'],
      ['south', 'mv1'],
      ['mv3', 'south'],
    ]);
  });

  it('offers only parents that keep the chain ending at the POI', () => {
    expect(collectorChildren(CHAINED_SITE, 'mv1')).toEqual(['mv2']);
    expect([...collectorDescendants(CHAINED_SITE, 'mv1')]).toEqual(['mv2', 'mv3']);
    expect(collectorParentOptions(CHAINED_SITE, 'mv1')).toEqual(['poi']); // the others are below it
    expect(collectorParentOptions(CHAINED_SITE, 'mv3')).toEqual(['poi', 'mv1', 'mv2']);
    expect(collectorParentOptions(CHAINED_SITE, 'mv2')).toEqual(['poi', 'mv1']);
  });

  it('checks ids and site names', () => {
    expect(idProblem(site(), 'bess', 'pv1', 'bess1')).toBe('pv1 is already used'); // one namespace
    expect(idProblem(site(), 'bess', 'poi', 'bess1')).toBe('"poi" is reserved');
    expect(idProblem(site(), 'bess', 'bad id', 'bess1')).toBe('Letters, digits, _ and - only');
    expect(idProblem(site(), 'collectors', 'mv2', 'mv1')).toBeNull();
    expect(siteNameProblem('My Site', [])).toBe('Lowercase letters, digits, _ and - only');
    expect(siteNameProblem('2bess_1pv', ['2bess_1pv'])).toBe('2bess_1pv already exists');
    expect(siteNameProblem('copy_1', ['2bess_1pv'])).toBeNull();
  });

  it('notices a change', () => {
    expect(hasDraftChanges(site(), site())).toBe(false);
    expect(hasDraftChanges(site(), setAt(site(), ['grid', 'sc_mva'], 50))).toBe(true);
  });
});
