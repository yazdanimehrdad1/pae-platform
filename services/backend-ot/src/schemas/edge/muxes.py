"""Pairing an edge mux with an edge-mode site, and its last reported status."""

from datetime import datetime
from typing import Self

from pydantic import BaseModel, Field, model_validator

from constants.network import NETWORK_BLOCKED_HOST_MESSAGE
from schemas.edge.device_status import EdgeDeviceHealth
from utils.outbound_hosts import is_forbidden_outbound_host


class EdgeMuxSettings(BaseModel):
    """Pair a box with a site, or change the pairing's settings."""

    name: str = Field(..., min_length=1, max_length=255, description="A label for the box, e.g. its serial number")
    aggregator_host: str | None = Field(
        None,
        max_length=255,
        description="The site aggregator on the site network, for devices that read from the aggregator; "
        "null = those devices are read at their own host",
    )
    aggregator_port: int = Field(502, ge=1, le=65535, description="Modbus TCP port of the site aggregator")

    @model_validator(mode="after")
    def _no_blank_text(self) -> Self:
        if self.name.strip() == "":
            raise ValueError("name must not be blank")
        if self.aggregator_host is not None and self.aggregator_host.strip() == "":
            raise ValueError("aggregator_host must not be blank (send null for none)")
        if self.aggregator_host is not None and is_forbidden_outbound_host(self.aggregator_host):
            raise ValueError(f"aggregator_host {NETWORK_BLOCKED_HOST_MESSAGE}")
        return self


class EdgeMuxResponse(BaseModel):
    """A site's paired box: its settings and what it last reported. The token is never returned."""

    site_id: int
    name: str
    token_prefix: str = Field(..., description="The token's first characters, to recognise it")
    aggregator_host: str | None
    aggregator_port: int
    last_seen_at: datetime | None = Field(None, description="When the box last called the cloud")
    software_version: str | None = Field(None, description="The edge mux version it last reported")
    last_fingerprint: str | None = Field(None, description="The plan fingerprint it last reported working with")
    current_fingerprint: str = Field(..., description="The site's plan fingerprint now")
    queue_depth: int | None = Field(None, description="Batches waiting in its queue, as last reported")
    last_reading_at: datetime | None = Field(None, description="Source time of the newest reading it delivered")
    last_used_at: datetime | None = Field(
        None, description="When the box's token was last accepted (updated at most once a minute)"
    )
    last_used_ip: str | None = Field(None, description="The address the box last called from")
    devices: list[EdgeDeviceHealth] = Field(
        default_factory=list, description="How the box last read each device of its plan, by device name"
    )
    created_at: datetime
    updated_at: datetime


class EdgeMuxTokenResponse(BaseModel):
    """The box's token, shown once: on pairing and on rotation. Only its hash is stored."""

    mux: EdgeMuxResponse
    token: str = Field(..., description="Put this on the box (EDGE_TOKEN); it cannot be shown again")
