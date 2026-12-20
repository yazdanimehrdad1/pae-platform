// Fixed example data for the "Show how" diagrams: one made-up day of a site with PV, so every
// explanation looks the same whatever the study holds. Pure: no React.

/** The example site's limits. */
export const EXAMPLE_IMPORT_LIMIT_KW = 400;
export const EXAMPLE_EXPORT_LIMIT_KW = 50;

// Hourly kW, hour 0 = midnight: a commercial load with an evening peak, and a large PV array.
const EXAMPLE_LOAD_KW = [180, 175, 170, 170, 175, 190, 240, 300, 360, 400, 420, 440, 450, 455, 460, 470, 500, 520, 500, 430, 330, 260, 210, 190];
const EXAMPLE_PV_KW = [0, 0, 0, 0, 0, 0, 15, 80, 190, 310, 420, 490, 520, 490, 420, 310, 190, 80, 15, 0, 0, 0, 0, 0];

export interface ExampleHour {
  hour: string; // "07:00"
  load: number;
  pv: number;
  grid: number; // load - PV: + import, - export
  overImport: [number, number]; // the band above the import limit (empty when under it)
  overExport: [number, number]; // the band below the export limit (empty when within it)
}

export function exampleDay(): ExampleHour[] {
  return EXAMPLE_LOAD_KW.map((load, index) => {
    const pv = EXAMPLE_PV_KW[index];
    const grid = load - pv;
    return {
      hour: `${String(index).padStart(2, '0')}:00`,
      load,
      pv,
      grid,
      overImport: [EXAMPLE_IMPORT_LIMIT_KW, Math.max(grid, EXAMPLE_IMPORT_LIMIT_KW)],
      overExport: [Math.min(grid, -EXAMPLE_EXPORT_LIMIT_KW), -EXAMPLE_EXPORT_LIMIT_KW],
    };
  });
}

/** What the example day asks of a battery: the largest kW and the kWh over each limit. */
export function exampleNeed(): { importKw: number; importKwh: number; exportKw: number; exportKwh: number } {
  const day = exampleDay();
  const overImport = day.map(hour => Math.max(hour.grid - EXAMPLE_IMPORT_LIMIT_KW, 0));
  const overExport = day.map(hour => Math.max(-hour.grid - EXAMPLE_EXPORT_LIMIT_KW, 0));
  const sum = (values: number[]) => values.reduce((total, value) => total + value, 0);
  return { importKw: Math.max(...overImport), importKwh: sum(overImport), exportKw: Math.max(...overExport), exportKwh: sum(overExport) };
}

/** The example battery: 100 kWh, 10-95% usable, 88% round trip. */
export const EXAMPLE_BATTERY = { energyKwh: 100, minSocPct: 10, maxSocPct: 95, roundTripPct: 88 };

export interface ExampleSize {
  powerKw: number;
  energyKwh: number;
  meets: boolean;
  reason: string;
}

/** A small grid of sizes against the example day's import peak: which pass, and why not. */
export function exampleSizes(): ExampleSize[] {
  const need = exampleNeed();
  const usable = (EXAMPLE_BATTERY.maxSocPct - EXAMPLE_BATTERY.minSocPct) / 100;
  const oneWay = Math.sqrt(EXAMPLE_BATTERY.roundTripPct / 100);
  const sizes: ExampleSize[] = [];
  for (const powerKw of [50, 100, 150]) {
    for (const energyKwh of [100, 200, 400]) {
      const deliverable = energyKwh * usable * oneWay;
      const enoughPower = powerKw >= need.importKw;
      const enoughEnergy = deliverable >= need.importKwh;
      const reason = enoughPower && enoughEnergy ? 'Meets' : !enoughPower && !enoughEnergy ? 'Power and energy too small' : enoughPower ? 'Energy too small' : 'Power too small';
      sizes.push({ powerKw, energyKwh, meets: enoughPower && enoughEnergy, reason });
    }
  }
  return sizes;
}
