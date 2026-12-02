import { describe, expect, it } from 'vitest';
import type { SiteDashboardRecord } from '@/api/types/siteDashboards';
import { rankChoices, rankedDashboards, rankingWith } from '@/features/site-dashboard/lib/ranking';

const dashboard = (id: number, rank: number | null) => ({ id, name: `D${id}`, rank }) as SiteDashboardRecord;

// Tab order 1..6; D3 ranked 1, D1 ranked 2, D5 ranked 3.
const DASHBOARDS = [dashboard(1, 2), dashboard(2, null), dashboard(3, 1), dashboard(4, null), dashboard(5, 3), dashboard(6, null)];

describe('rankedDashboards', () => {
  it('keeps the ranked ones, rank 1 first', () => {
    expect(rankedDashboards(DASHBOARDS).map(ranked => ranked.id)).toEqual([3, 1, 5]);
    expect(rankedDashboards([dashboard(1, null)])).toEqual([]);
  });
});

describe('rankChoices', () => {
  it('offers the taken ranks to a ranked dashboard', () => {
    expect(rankChoices(DASHBOARDS, 1)).toEqual([1, 2, 3]);
  });

  it('offers the next free rank too to an unranked one', () => {
    expect(rankChoices(DASHBOARDS, 2)).toEqual([1, 2, 3, 4]);
  });

  it('offers no more than 5', () => {
    const full = [1, 2, 3, 4, 5].map(id => dashboard(id, id)).concat(dashboard(6, null));
    expect(rankChoices(full, 6)).toEqual([1, 2, 3, 4, 5]);
  });
});

describe('rankingWith', () => {
  it('swaps two ranked dashboards', () => {
    expect(rankingWith(DASHBOARDS, 5, 1)).toEqual([5, 1, 3]);
  });

  it('gives an unranked dashboard the next free rank', () => {
    expect(rankingWith(DASHBOARDS, 2, 4)).toEqual([3, 1, 5, 2]);
  });

  it('gives an unranked dashboard a taken rank, unranking its holder', () => {
    expect(rankingWith(DASHBOARDS, 2, 2)).toEqual([3, 2, 5]);
  });

  it('unranks, and the later ones move up', () => {
    expect(rankingWith(DASHBOARDS, 3, null)).toEqual([1, 5]);
  });

  it('leaves the ranking as is for the rank it has', () => {
    expect(rankingWith(DASHBOARDS, 1, 2)).toEqual([3, 1, 5]);
  });
});
