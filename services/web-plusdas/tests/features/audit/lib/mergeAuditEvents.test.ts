import { describe, expect, it } from 'vitest';
import { mergeAuditEvents, type MergeableAuditEvent } from '@/features/audit/lib/mergeAuditEvents';

const event = (source: string, id: number, minute: number): MergeableAuditEvent => ({
  source,
  id,
  occurred_at: `2026-12-15T10:${String(minute).padStart(2, '0')}:00Z`,
});

const keys = (rows: MergeableAuditEvent[]) => rows.map(row => `${row.source}:${row.id}`);

describe('mergeAuditEvents', () => {
  it('merges every loaded event newest first when no source has more', () => {
    const merged = mergeAuditEvents([
      { events: [event('backend-ot', 3, 50), event('backend-ot', 2, 20)], hasMore: false },
      { events: [event('intelli-gateway', 9, 40), event('intelli-gateway', 8, 10)], hasMore: false },
    ]);
    expect(keys(merged.rows)).toEqual(['backend-ot:3', 'intelli-gateway:9', 'backend-ot:2', 'intelli-gateway:8']);
    expect(merged.sourcesToLoad).toEqual([]);
  });

  it('holds back events older than the oldest loaded event of a source with more pages', () => {
    const merged = mergeAuditEvents([
      { events: [event('backend-ot', 3, 50), event('backend-ot', 2, 30)], hasMore: true },
      { events: [event('intelli-gateway', 9, 40), event('intelli-gateway', 8, 10)], hasMore: false },
    ]);
    // backend-ot may have events between 10:10 and 10:30 still unloaded, so the gateway's 10:10 waits.
    expect(keys(merged.rows)).toEqual(['backend-ot:3', 'intelli-gateway:9', 'backend-ot:2']);
    expect(merged.sourcesToLoad).toEqual([0]);
  });

  it('uses the highest boundary when several sources have more, and loads only that one', () => {
    const merged = mergeAuditEvents([
      { events: [event('backend-ot', 3, 50), event('backend-ot', 2, 30)], hasMore: true },
      { events: [event('intelli-gateway', 9, 40), event('intelli-gateway', 8, 35)], hasMore: true },
    ]);
    expect(keys(merged.rows)).toEqual(['backend-ot:3', 'intelli-gateway:9', 'intelli-gateway:8']);
    expect(merged.sourcesToLoad).toEqual([1]);
  });

  it('shows nothing from the others while a source with more pages has none loaded yet', () => {
    const merged = mergeAuditEvents([
      { events: [], hasMore: true },
      { events: [event('intelli-gateway', 9, 40)], hasMore: false },
    ]);
    expect(merged.rows).toEqual([]);
    expect(merged.sourcesToLoad).toEqual([0]);
  });

  it('orders events at the same time by source, then newest id first', () => {
    const merged = mergeAuditEvents([
      { events: [event('intelli-gateway', 5, 20)], hasMore: false },
      { events: [event('backend-ot', 7, 20), event('backend-ot', 6, 20)], hasMore: false },
    ]);
    expect(keys(merged.rows)).toEqual(['backend-ot:7', 'backend-ot:6', 'intelli-gateway:5']);
  });
});
