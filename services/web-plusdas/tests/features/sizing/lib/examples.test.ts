import { describe, expect, it } from 'vitest';
import { EXAMPLE_EXPORT_LIMIT_KW, EXAMPLE_IMPORT_LIMIT_KW, exampleDay, exampleNeed, exampleSizes } from '@/features/sizing/lib/examples';

describe('example data for the diagrams', () => {
  it('is one day of 24 hours, with bands only where a limit is broken', () => {
    const day = exampleDay();
    expect(day).toHaveLength(24);
    const evening = day[17];
    expect(evening.grid).toBe(440);
    expect(evening.overImport).toEqual([EXAMPLE_IMPORT_LIMIT_KW, 440]);
    const noon = day[12];
    expect(noon.grid).toBe(-70);
    expect(noon.overExport).toEqual([-70, -EXAMPLE_EXPORT_LIMIT_KW]);
    expect(day[3].overImport).toEqual([EXAMPLE_IMPORT_LIMIT_KW, EXAMPLE_IMPORT_LIMIT_KW]);
  });

  it('asks for a power and an energy the example sizes straddle', () => {
    expect(exampleNeed()).toEqual({ importKw: 85, importKwh: 155, exportKw: 20, exportKwh: 20 });
    const sizes = exampleSizes();
    expect(sizes).toHaveLength(9);
    expect(sizes.find(size => size.powerKw === 50 && size.energyKwh === 400)?.reason).toBe('Power too small');
    expect(sizes.find(size => size.powerKw === 150 && size.energyKwh === 100)?.reason).toBe('Energy too small');
    expect(sizes.find(size => size.powerKw === 50 && size.energyKwh === 100)?.reason).toBe('Power and energy too small');
    expect(sizes.find(size => size.powerKw === 100 && size.energyKwh === 400)?.meets).toBe(true);
  });
});
