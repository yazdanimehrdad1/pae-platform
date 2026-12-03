import { describe, expect, it } from 'vitest';
import { isSiteIdList, movedOrder, orderSites } from '@/features/sites/lib/siteOrder';

// As backend-ot sends them: newest first.
const SITES = [{ id: '1004' }, { id: '1003' }, { id: '1002' }, { id: '1001' }];
const ids = (sites: { id: string }[]) => sites.map(site => site.id);

describe('orderSites', () => {
  it('keeps backend-ot\'s order when nothing is saved', () => {
    expect(ids(orderSites(SITES, []))).toEqual(['1004', '1003', '1002', '1001']);
  });

  it('puts the saved sites first, then the others in backend-ot\'s order', () => {
    expect(ids(orderSites(SITES, ['1001', '1003']))).toEqual(['1001', '1003', '1004', '1002']);
  });

  it('skips sites that are gone and repeated ids', () => {
    expect(ids(orderSites(SITES, ['9999', '1002', '1002']))).toEqual(['1002', '1004', '1003', '1001']);
  });
});

describe('movedOrder', () => {
  const order = ['a', 'b', 'c', 'd'];

  it('moves up, down and to the top', () => {
    expect(movedOrder(order, 'c', 'up')).toEqual(['a', 'c', 'b', 'd']);
    expect(movedOrder(order, 'b', 'down')).toEqual(['a', 'c', 'b', 'd']);
    expect(movedOrder(order, 'd', 'top')).toEqual(['d', 'a', 'b', 'c']);
  });

  it('changes nothing at the ends or for an unknown site', () => {
    expect(movedOrder(order, 'a', 'up')).toBe(order);
    expect(movedOrder(order, 'a', 'top')).toBe(order);
    expect(movedOrder(order, 'd', 'down')).toBe(order);
    expect(movedOrder(order, 'x', 'up')).toBe(order);
  });
});

describe('isSiteIdList', () => {
  it('accepts only a list of strings', () => {
    expect(isSiteIdList(['1001'])).toBe(true);
    expect(isSiteIdList([])).toBe(true);
    expect(isSiteIdList([1001])).toBe(false);
    expect(isSiteIdList('1001')).toBe(false);
  });
});
