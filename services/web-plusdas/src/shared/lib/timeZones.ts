import { BROWSER_TIME_ZONE } from "@/shared/hooks/useDisplayTimeZone";

// The IANA time zones a site can be in, for the site form's picker. The list is the browser's own
// (backend-ot accepts any IANA name and stores it canonical). supportedValuesOf is newer than the
// TypeScript lib in use, and missing in old browsers, hence the accessor and the fallback.

export interface TimeZoneOption {
  zone: string;
  /** "Los Angeles" */
  city: string;
  /** "UTC−07:00", the offset right now (it changes with DST). */
  offset: string;
}

export interface TimeZoneGroup {
  region: string;
  zones: TimeZoneOption[];
}

/** The US zones, as people name them, for pickers limited to the US (e.g. sizing, whose tariffs
 * come from the US Utility Rate Database). */
export const US_TIME_ZONES: readonly { zone: string; name: string }[] = [
  { zone: 'America/New_York', name: 'Eastern' },
  { zone: 'America/Chicago', name: 'Central' },
  { zone: 'America/Denver', name: 'Mountain' },
  { zone: 'America/Phoenix', name: 'Mountain, Arizona (no daylight saving)' },
  { zone: 'America/Los_Angeles', name: 'Pacific' },
  { zone: 'America/Anchorage', name: 'Alaska' },
  { zone: 'Pacific/Honolulu', name: 'Hawaii' },
  { zone: 'America/Puerto_Rico', name: 'Atlantic, Puerto Rico' },
];

/** One group of the given zones, named, in the given order. A `current` value that isn't among
 * them (a study saved before the list was limited) is listed too, so it stays visible. */
export function namedTimeZoneGroup(
  region: string,
  zones: readonly { zone: string; name: string }[],
  current = '',
  at: Date = new Date(),
): TimeZoneGroup {
  const listed = current && isTimeZone(current) && !zones.some(option => option.zone === current)
    ? [...zones, { zone: current, name: current }]
    : zones;
  return { region, zones: listed.map(option => ({ zone: option.zone, city: option.name, offset: utcOffset(option.zone, at) })) };
}

function supportedTimeZones(): string[] {
  const supportedValuesOf = (Intl as unknown as { supportedValuesOf?: (key: "timeZone") => string[] }).supportedValuesOf;
  return supportedValuesOf?.("timeZone") ?? [];
}

export function isTimeZone(value: string): boolean {
  try {
    new Intl.DateTimeFormat("en-US", { timeZone: value });
    return true;
  } catch {
    return false;
  }
}

/** The zone's offset from UTC at `at`: "UTC+05:30", "UTC−07:00", "UTC+00:00". */
export function utcOffset(zone: string, at: Date = new Date()): string {
  const name = new Intl.DateTimeFormat("en-US", { timeZone: zone, timeZoneName: "longOffset" })
    .formatToParts(at)
    .find(part => part.type === "timeZoneName")?.value ?? "GMT";
  const offset = name.replace("GMT", "");
  return `UTC${offset === "" ? "+00:00" : offset.replace("-", "−")}`;
}

function toOption(zone: string, at: Date): TimeZoneOption {
  const city = zone.includes("/") ? zone.slice(zone.indexOf("/") + 1).replace(/_/g, " ").replace(/\//g, " / ") : zone;
  return { zone, city, offset: utcOffset(zone, at) };
}

/** Every zone, grouped by region (UTC first, then regions A to Z, cities A to Z). `extra` (e.g. a
 * site's stored zone the browser doesn't list) is included too. */
export function timeZoneGroups(extra: string[] = [], at: Date = new Date()): TimeZoneGroup[] {
  const zones = [...new Set(["UTC", BROWSER_TIME_ZONE, ...supportedTimeZones(), ...extra])].filter(isTimeZone);
  const byRegion = new Map<string, TimeZoneOption[]>();
  for (const zone of zones) {
    const region = zone.includes("/") ? zone.slice(0, zone.indexOf("/")) : "UTC";
    byRegion.set(region, [...(byRegion.get(region) ?? []), toOption(zone, at)]);
  }
  return [...byRegion]
    .map(([region, options]) => ({ region, zones: options.sort((first, second) => first.zone.localeCompare(second.zone)) }))
    .sort((first, second) => (first.region === "UTC" ? -1 : second.region === "UTC" ? 1 : first.region.localeCompare(second.region)));
}
