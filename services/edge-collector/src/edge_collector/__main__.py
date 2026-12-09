"""Run the edge collector: `python -m edge_collector`."""

import asyncio
import logging
import signal
import sys

from edge_collector import VERSION
from edge_collector.cloud import CloudClient
from edge_collector.config import Settings
from edge_collector.modbus_reader import ModbusTcpReader
from edge_collector.queue import BatchQueue
from edge_collector.runner import QUEUE_FILE, Collector, heartbeat_path

logger = logging.getLogger("edge_collector")

UNPAIRED_RECHECK_SECONDS = 30.0


async def _wait_for_token(settings: Settings) -> str:
    """Until the box is paired (a token in EDGE_TOKEN_FILE), stay up and healthy, and check again."""
    announced = False
    while True:
        token = settings.read_token()
        if token:
            return token
        if not announced:
            logger.warning("no token yet (EDGE_TOKEN_FILE / EDGE_TOKEN): pair this box in PlusDAS first")
            announced = True
        heartbeat_path(settings.data_dir).touch()
        await asyncio.sleep(UNPAIRED_RECHECK_SECONDS)


async def main() -> None:
    settings = Settings()
    logging.basicConfig(level=settings.log_level.upper(), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    logger.info("edge-collector %s, cloud %s, data in %s", VERSION, settings.cloud_url, settings.data_dir)
    token = await _wait_for_token(settings)
    cloud = CloudClient(settings.cloud_url, token, settings.http_timeout_seconds)
    queue = BatchQueue(settings.data_dir / QUEUE_FILE, settings.max_queue_batches)
    collector = Collector(settings=settings, cloud=cloud, reader=ModbusTcpReader(settings.modbus_timeout_seconds), queue=queue)
    loop = asyncio.get_running_loop()
    if sys.platform != "win32":
        for stop_signal in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(stop_signal, collector.stopping.set)
    try:
        await collector.run()
    finally:
        await cloud.aclose()
        logger.info("stopped; %s batch(es) stay queued", queue.depth())
        queue.close()


if __name__ == "__main__":
    asyncio.run(main())
