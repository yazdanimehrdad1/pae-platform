import { describe, expect, it } from 'vitest';
import {
  pruneSeriesStyles, resolveSeriesStyles, sanitizeSeriesStyles, toHexColor,
} from '@/features/historian/lib/seriesStyles';
import { QUANTITY_COLORS, SERIES_COLORS as FALLBACK_COLORS } from '@/shared/lib/chartPalette';

describe('resolveSeriesStyles', () => {
  it('gives each line a distinct automatic colour, solid, 2 px by default', () => {
    const styles = resolveSeriesStyles(['7', '9']);
    expect(styles.get('7')).toEqual({ color: FALLBACK_COLORS[0], dash: 'solid', width: 2 });
    expect(styles.get('9')).toEqual({ color: FALLBACK_COLORS[1], dash: 'solid', width: 2 });
  });

  it('draws a PV forecast dashed by default', () => {
    expect(resolveSeriesStyles(['fc:site:pv_power']).get('fc:site:pv_power')?.dash).toBe('dashed');
  });

  it('draws the load forecast dashed by default', () => {
    expect(resolveSeriesStyles(['lf:site:load_kw']).get('lf:site:load_kw')?.dash).toBe('dashed');
  });

  it('uses the fields the user changed and the defaults for the rest', () => {
    const styles = resolveSeriesStyles(['7', '9'], { '9': { color: '#ff0000', dash: 'dotted' } });
    expect(styles.get('9')).toEqual({ color: '#ff0000', dash: 'dotted', width: 2 });
    expect(styles.get('7')?.dash).toBe('solid');
  });

  it('never gives an automatic line a colour the user picked', () => {
    const styles = resolveSeriesStyles(['7', '9'], { '9': { color: FALLBACK_COLORS[0].toLowerCase() } });
    expect(styles.get('7')?.color).toBe(FALLBACK_COLORS[1]);
  });

  it('colours a line by the quantity its unit measures, not by its name', () => {
    const units: Record<string, string | null> = { '1': 'kW', '2': 'kvar', '3': 'kWh', '4': 'V', '5': 'kV', 'fn:7': null };
    const styles = resolveSeriesStyles(Object.keys(units), {}, key => units[key]);
    expect(styles.get('1')?.color).toBe(QUANTITY_COLORS.activePower);
    expect(styles.get('2')?.color).toBe(QUANTITY_COLORS.reactivePower);
    // Energy isn't power: it takes the series palette, like a second voltage and a unitless line.
    expect(styles.get('3')?.color).toBe(FALLBACK_COLORS[0]);
    expect(styles.get('4')?.color).toBe(QUANTITY_COLORS.voltage);
    expect(styles.get('5')?.color).toBe(FALLBACK_COLORS[1]);
    expect(styles.get('fn:7')?.color).toBe(FALLBACK_COLORS[2]);
  });

  it('ignores point-like names when the unit says nothing', () => {
    expect(resolveSeriesStyles(['lf:site:load_kw']).get('lf:site:load_kw')?.color).toBe(FALLBACK_COLORS[0]);
  });
});

describe('sanitizeSeriesStyles', () => {
  it('keeps valid fields and drops the rest', () => {
    expect(sanitizeSeriesStyles({
      '7': { color: '#00ff00', dash: 'wavy', width: 9 },
      '9': { dash: 'dotted', width: 3 },
      '11': { color: 'red' },
    })).toEqual({ '7': { color: '#00ff00' }, '9': { dash: 'dotted', width: 3 } });
  });

  it('returns undefined for nothing valid', () => {
    expect(sanitizeSeriesStyles(undefined)).toBeUndefined();
    expect(sanitizeSeriesStyles(['#fff'])).toBeUndefined();
    expect(sanitizeSeriesStyles({ '7': { color: 'blue' } })).toBeUndefined();
  });
});

describe('pruneSeriesStyles', () => {
  it('drops the styles of points no longer on the trend', () => {
    expect(pruneSeriesStyles({ '7': { width: 1 }, '9': { width: 3 } }, ['9'])).toEqual({ '9': { width: 3 } });
    expect(pruneSeriesStyles({ '7': { width: 1 } }, [])).toBeUndefined();
  });
});

describe('toHexColor', () => {
  it('keeps hex and converts an automatic hsl colour', () => {
    expect(toHexColor('#3B82F6')).toBe('#3b82f6');
    expect(toHexColor('hsl(0, 100%, 50%)')).toBe('#ff0000');
    expect(toHexColor('hsl(120, 100%, 25%)')).toBe('#008000');
  });
});
