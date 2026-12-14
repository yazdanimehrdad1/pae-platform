"""Scheduled jobs: Modbus polling (cloud-mode sites), alarm evaluation, and profile virtual points."""

from datetime import UTC, datetime

from db.sites import get_all_sites
from helpers.alarms.evaluation import evaluate_all_sites_alarms
from helpers.modbus.poll_sites import poll_cloud_sites
from helpers.profile_points.compute import compute_all_sites_profile_points
from logger import get_logger

logger = get_logger(__name__)


async def cron_job_poll_modbus_registers_all_sites() -> None:
    """
    Scheduled job to poll Modbus registers for every cloud-mode site (an edge site's collector pushes its own).

    All sites in one cycle: one lane per endpoint, lanes in parallel (helpers.modbus.poll_sites).
    """
    logger.info("Starting Modbus polling job for all sites")
    try:
        #TODO: consider getting this from cache if possible to reduce database load
        all_sites = await get_all_sites()
        cloud_sites = [site for site in all_sites if site.acquisition_mode == "cloud"]
        logger.info(f"Retrieved {len(all_sites)} site(s) from database; polling the {len(cloud_sites)} in cloud mode")
        await poll_cloud_sites(cloud_sites)
    except Exception as e:
        # Don't re-raise - let scheduler handle retry on next interval
        logger.error(f"Error in Modbus polling job for all sites: {e}", exc_info=True)


async def cron_job_evaluate_alarms_all_sites() -> None:
    """
    Scheduled job to evaluate every site's alarms from stored readings, recording raises and clears.
    """
    try:
        await evaluate_all_sites_alarms(datetime.now(UTC))
    except Exception as e:
        # Don't re-raise - let scheduler handle retry on next interval
        logger.error(f"Error in alarm evaluation job: {e}", exc_info=True)


async def cron_job_compute_profile_points_all_sites() -> None:
    """
    Scheduled job to compute and store every site's profile virtual points from stored readings.
    """
    try:
        await compute_all_sites_profile_points(datetime.now(UTC))
    except Exception as e:
        # Don't re-raise - the next interval computes the same windows again
        logger.error(f"Error in profile virtual point job: {e}", exc_info=True)
