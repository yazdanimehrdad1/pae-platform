"""Request bodies of the HTTP API."""

from pydantic import BaseModel, ConfigDict, Field

from optimizer.schemas.sizing import StudyInputs


class StudyWriteRequest(BaseModel):
    """Create or replace a study. Replacing its inputs clears its last result."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)
    inputs: StudyInputs = Field(default_factory=StudyInputs)
