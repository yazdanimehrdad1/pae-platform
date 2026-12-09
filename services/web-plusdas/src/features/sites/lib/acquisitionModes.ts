import type { SiteRecord } from "@/api/types/sites";

// Where a site's readings come from, chosen when the site is onboarded. Only this choice lives on
// the site; the cloud link and edge box pairing are set up elsewhere.

export type AcquisitionMode = SiteRecord["acquisition_mode"];

export const ACQUISITION_MODE_LABELS: Record<AcquisitionMode, string> = {
  cloud: "Cloud polling",
  edge: "Edge collector",
};

export const ACQUISITION_MODE_HINTS: Record<AcquisitionMode, string> = {
  cloud: "PlusDAS reads the site's devices over the network. No equipment on site; readings are lost while the link is down.",
  edge: "A PlusDAS box on site reads the devices and sends the readings. Nothing is lost while the link is down.",
};
