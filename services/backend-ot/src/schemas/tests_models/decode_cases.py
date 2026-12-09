"""The published decode test cases (contracts/modbus/backend-ot.decode-cases.json).

Raw registers in, the value backend-ot stores out. Every copy of the decode logic (backend-ot's cloud
poller, the edge collector) must give the same value for every case.
"""

from pydantic import BaseModel, ConfigDict, Field


class DecodeCaseInput(BaseModel):
    """One point and the registers read for it, starting at the point's address."""

    model_config = ConfigDict(extra="forbid")

    name: str
    registers: list[int] = Field(..., description="Register values (0-65535) at address, address+1, ...")
    size: int = Field(..., ge=1, description="Registers the point spans (more than given = unreadable)")
    data_type: str
    byte_order: str = "big"
    word_order: str = "msw_first"
    scale_factor: float | None = None


class DecodeCase(DecodeCaseInput):
    expected: float | int | bool | None = Field(..., description="The stored value; null = stored as unreadable")


class DecodeCasesContract(BaseModel):
    model_config = ConfigDict(extra="forbid")

    contract: str
    version: str
    rules: list[str]
    cases: list[DecodeCase]
