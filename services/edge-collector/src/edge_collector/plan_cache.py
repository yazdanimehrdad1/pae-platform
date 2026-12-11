"""The poll plan on disk: the box needs the cloud once, then keeps collecting from its cached plan
through WAN outages and restarts. A box with no plan yet doesn't collect."""

import logging
import os
from pathlib import Path

from pydantic import ValidationError

from edge_collector.schemas.backend_ot import EdgePollPlan

logger = logging.getLogger(__name__)


def load_plan(path: Path) -> EdgePollPlan | None:
    if not path.is_file():
        return None
    try:
        return EdgePollPlan.model_validate_json(path.read_text(encoding="utf-8"))
    except (ValidationError, OSError) as error:
        logger.error("cached plan at %s is unreadable (%s); waiting for the cloud", path, error)
        return None


def save_plan(path: Path, plan: EdgePollPlan) -> None:
    """Write atomically: a power cut mid-write leaves the old plan, never half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
    os.replace(temporary, path)
