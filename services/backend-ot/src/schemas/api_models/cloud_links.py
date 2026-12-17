"""A cloud-mode site's link: how backend-ot's poller reaches the site's aggregator.

Separate from the site on purpose: onboarding only picks the acquisition mode, and the link is set
up on its own. A site without a link uses the global AGGREGATOR_MODBUS_HOST/PORT.
"""

from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

from constants.network import NETWORK_BLOCKED_HOST_MESSAGE
from utils.outbound_hosts import is_forbidden_outbound_host

# vpn        - Modbus runs inside a VPN between the cloud and the site
# allow_list - plain Modbus over the internet to a site address that allows only the cloud's egress IP
CloudLinkType = Literal["vpn", "allow_list"]


class CloudLinkUpsertRequest(BaseModel):
    """Create or replace a site's cloud link."""

    aggregator_host: str = Field(
        ..., min_length=1, max_length=255, description="Host or IP the cloud reaches the site's aggregator at"
    )
    aggregator_port: int = Field(502, ge=1, le=65535, description="Modbus TCP port of the site's aggregator")
    link_type: CloudLinkType = Field(
        ..., description="'vpn' (Modbus inside a VPN) or 'allow_list' (plain Modbus over the internet)"
    )
    allow_list_risk_accepted: bool = Field(
        False,
        description="The client accepted unencrypted Modbus over the internet; required for 'allow_list'",
    )

    @model_validator(mode="after")
    def _allow_list_needs_accepted_risk(self) -> Self:
        if self.aggregator_host.strip() == "":
            raise ValueError("aggregator_host must not be blank")
        if is_forbidden_outbound_host(self.aggregator_host):
            raise ValueError(f"aggregator_host {NETWORK_BLOCKED_HOST_MESSAGE}")
        if self.link_type == "allow_list" and not self.allow_list_risk_accepted:
            raise ValueError("an allow_list link needs allow_list_risk_accepted=true")
        return self


class CloudLinkResponse(BaseModel):
    """A site's stored cloud link."""

    site_id: int
    aggregator_host: str
    aggregator_port: int
    link_type: CloudLinkType
    allow_list_risk_accepted: bool
    created_at: datetime
    updated_at: datetime
