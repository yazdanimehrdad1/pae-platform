// Units the optimizer accepts for a load profile point (it converts them to kW).
const POWER_UNITS = new Set(['w', 'kw', 'mw']);

export function isPowerUnit(unit: string | null | undefined): boolean {
  return POWER_UNITS.has((unit ?? '').trim().toLowerCase());
}
