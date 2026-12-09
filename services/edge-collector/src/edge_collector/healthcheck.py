"""The container health check: healthy while the heartbeat file is fresh (`python -m edge_collector.healthcheck`)."""

import sys
import time

from edge_collector.config import Settings
from edge_collector.runner import heartbeat_path


def is_healthy(max_age_seconds: float) -> bool:
    path = heartbeat_path(Settings().data_dir)
    return path.is_file() and time.time() - path.stat().st_mtime <= max_age_seconds


if __name__ == "__main__":
    settings = Settings()
    sys.exit(0 if is_healthy(max(60.0, settings.poll_interval_seconds * 6)) else 1)
