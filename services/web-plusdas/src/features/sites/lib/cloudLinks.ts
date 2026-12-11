import type { CloudLinkType } from "@/api/types/cloudLinks";

// How the cloud reaches a cloud-mode site's aggregator.

export const CLOUD_LINK_TYPE_LABELS: Record<CloudLinkType, string> = {
  vpn: "VPN",
  allow_list: "Public IP allow-list",
};

export const CLOUD_LINK_TYPE_HINTS: Record<CloudLinkType, string> = {
  vpn: "Modbus runs inside a VPN between PlusDAS and the site.",
  allow_list: "Plain Modbus over the internet to an address that only accepts PlusDAS's fixed IP. Unencrypted.",
};
