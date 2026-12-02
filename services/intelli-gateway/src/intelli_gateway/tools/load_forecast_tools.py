"""The load forecast tool: reads the stored forecast through LoadForecastService."""

from collections.abc import Callable
from datetime import datetime, timedelta

from pydantic import Field

from intelli_gateway.load_forecast.service import LoadForecastService
from intelli_gateway.schemas.context import RequestContext
from intelli_gateway.schemas.load_forecast import UNITS
from intelli_gateway.schemas.tools import JSONValue, ToolInput
from intelli_gateway.tools.base import ToolDefinition, ToolError, tool
from intelli_gateway.utils.exceptions import NotFoundError


class LoadForecastInput(ToolInput):
    hours: int = Field(default=24, ge=1, le=48, description="Hours ahead from now (1-48).")


def build_load_forecast_tools(
    load_forecast: LoadForecastService, clock: Callable[[], datetime]
) -> list[ToolDefinition]:
    @tool(
        name="get_load_forecast",
        description="""
Get this site's load (consumption) forecast, hour by hour from now, in kW. It is a similar-day
profile: each hour is the mean of the same hour on recent days of the same type (weekday or
weekend), so it does not react to weather or unusual events. Use it to anticipate demand or
compare live load with what is typical.
""",
        input_model=LoadForecastInput,
    )
    async def get_load_forecast(args: LoadForecastInput, ctx: RequestContext) -> JSONValue:
        if ctx.site_id is None:
            raise ToolError("no site in request context")
        start = clock().replace(minute=0, second=0, microsecond=0)
        try:
            result = await load_forecast.get_as_forecast(
                ctx.site_id, start, start + timedelta(hours=args.hours), resolution_minutes=60
            )
        except NotFoundError as error:
            raise ToolError(
                str(error),
                hint="no load source point may be chosen for this site, or there isn't enough "
                "history yet",
            ) from error
        rows: list[JSONValue] = [
            {
                "start": interval.interval_start.isoformat(),
                "load_kw": round(interval.load_kw, 1),
                "days_used": interval.days_used,
            }
            for interval in result.intervals
        ]
        units: dict[str, JSONValue] = dict(UNITS)
        return {
            "method": result.method,
            "issued_at": result.issued_at.isoformat(),
            "units": units,
            "hourly": rows,
        }

    return [get_load_forecast]
